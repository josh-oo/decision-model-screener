"""One archive with everything behind the paper's numbers, for the case that this server is no longer accessible.

Unpacked, it is a working copy of the repo in which the report scripts run without a GPU:
  - all files tracked by git (this repo and paper/latex), plus the full history of both as git bundles in git/
  - results/: per-review values, tables, raw LGAR and Jev responses
  - runs/: every per-record score file, answer file, config and log (no model weights)
  - labels of every dataset (*.meta.jsonl), the training, val and test records, and the raw benchmark files the reports read
  - screener-release.zip: the release with the five PicoJev adapters
Not in it: base models, merged models, adapters of the ablations, PubMed and its embeddings.

PRIVATE: holds abstracts and the experts' assessments. Do not put it on a public service.

  .venv/bin/python scripts/paper_bundle.py [output folder, default runs/paper_bundle]
  -> paper-results-<date>.tar.zst, its .sha256; the archive holds MANIFEST.sha256 and RESTORE.md
"""
import datetime
import hashlib
import os
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
os.chdir(ROOT)
OUT = Path(sys.argv[1] if len(sys.argv) > 1 else "runs/paper_bundle").resolve()
NAME = f"paper-results-{datetime.date.today()}"

SKIP_RUNS = {"release_test", "release_host", "trackio", "paper_bundle", "bm25_pubmed/tf"}   # copies and rebuildable indexes
SKIP_DIRS = {"merged", "adapter", "__pycache__", ".ipynb_checkpoints"}
WEIGHTS = {".safetensors", ".pt", ".pth", ".bin", ".zst"}
RAW = ["data/criteria", "data/release/rows/benchmark", "data/release/raw/clef_tar", "data/raw/akinseloyin2024qa",
       "data/raw/akinseloyin2024", "data/raw/clef_tar_2019_task1_official", "data/raw/tar2019",
       "data/raw/sakrifor_tar_2019task1", "data/raw/intervention.abs.qrels", "data/raw/intervention.content.qrels",
       "data/raw/synergyplus_osf", "data/raw/synergy/synergy-dataset-plus", "data/release/rows/cochrane",
       "data/release/rows/dta", "data/processed/cochrane/references.jsonl",
       "data/processed/onejev/review-criteria__record-title+abstract__label-abstract_else_final__train-neg1__"
       "plus-cochrane-train_neg1__slot/val.jsonl", "data/raw/boolean_replay", "data/processed/boolean_replay_text.jsonl",
       "screener-release.zip"]

RESTORE = f"""# {NAME}

PRIVATE: contains abstracts and expert assessments; do not publish.

    sha256sum -c {NAME}.tar.zst.sha256
    zstd -dc {NAME}.tar.zst | tar xf -
    cd {NAME} && sha256sum --quiet -c MANIFEST.sha256
    python3.12 -m venv .venv && .venv/bin/pip install -r requirements.txt

Run the report scripts from this folder, e.g. `.venv/bin/python scripts/release_per_review.py` (all per-review values and
significance tests). README.md, FINDINGS.md and paper/source-notes.md say which script makes which number.
Git history: `git clone git/repo.bundle` and `git clone git/paper-latex.bundle`.
Model weights: screener-release.zip (the five PicoJev adapters); all reported adapters are in the private HF repo.
"""


def git(*args, cwd="."):
    return subprocess.run(["git", *args], cwd=cwd, check=True, capture_output=True, text=True).stdout


def walk(top, skip=()):
    for d, dirs, files in os.walk(top, followlinks=True):
        dirs[:] = [x for x in dirs if x not in SKIP_DIRS and not x.startswith("checkpoint")
                   and os.path.relpath(f"{d}/{x}", top) not in skip]
        yield from (f"{d}/{f}" for f in files if Path(f).suffix not in WEIGHTS and f != "tokenizer.json")


files = {f for f in git("ls-files", "-co", "--exclude-standard").splitlines() if os.path.isfile(f)}
files |= {f"paper/latex/{f}" for f in git("ls-files", "-co", "--exclude-standard", cwd="paper/latex").splitlines()
          if os.path.isfile(f"paper/latex/{f}")}
files |= set(walk("results")) | set(walk("runs", SKIP_RUNS))
files |= {str(p) for p in Path("data").rglob("*.meta.jsonl") if p.is_file()}
for r in RAW:
    assert os.path.exists(r), f"missing: {r}"
    files |= {r} if os.path.isfile(r) else set(walk(r))
files = sorted(f for f in files if os.path.isfile(f) and Path(f).name != ".env")

env = dict(line.strip().split("=", 1) for line in open(".env") if "=" in line)
secrets = [v.strip("'\"").encode() for k, v in env.items() if k != "TRACKIO_SERVER_URL" and len(v) >= 16]   # a local address
OUT.mkdir(parents=True, exist_ok=True)
with tempfile.TemporaryDirectory(dir=OUT) as tmp:
    tmp = Path(tmp)
    (tmp / "git").mkdir()
    git("bundle", "create", str(tmp / "git/repo.bundle"), "--all")
    git("bundle", "create", str(tmp / "git/paper-latex.bundle"), "--all", cwd="paper/latex")
    (tmp / "RESTORE.md").write_text(RESTORE)

    manifest, size = [], 0
    for f in files + ["git/repo.bundle", "git/paper-latex.bundle", "RESTORE.md"]:
        data = (ROOT / f if f in files else tmp / f).read_bytes()
        if any(s in data for s in secrets):
            sys.exit(f"STOP: {f} contains a key from .env")
        manifest.append(f"{hashlib.sha256(data).hexdigest()}  {f}\n")
        size += len(data)
    (tmp / "MANIFEST.sha256").write_text("".join(manifest))
    (tmp / "list").write_text("\n".join(files) + "\n")

    archive = OUT / f"{NAME}.tar.zst"
    subprocess.run(["tar", "-c", "-h", "-f", str(archive), "-I", "zstd -T16 -10", "--transform", f"s,^,{NAME}/,",
                    "-C", str(ROOT), "-T", str(tmp / "list"),
                    "-C", str(tmp), "git", "RESTORE.md", "MANIFEST.sha256"], check=True)

with open(archive, "rb") as fh:
    digest = hashlib.file_digest(fh, "sha256").hexdigest()
Path(f"{archive}.sha256").write_text(f"{digest}  {archive.name}\n")
print(f"{archive}: {len(manifest)} files, {size / 1e9:.1f} GB unpacked, {archive.stat().st_size / 1e9:.2f} GB packed")
