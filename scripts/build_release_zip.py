"""Builds the two anonymous archives of the code release from release/ (files git tracks or would track, never ignored ones):

  screener-release-code.zip   code, labels, results (within ARR's 200 MB per supplementary archive)
  screener-release.zip        the same plus weights/: the five adapters of the paper (not in git)

release/weights/<run>/ is exported from runs/final/ if missing: the adapter as trained, its config with the base model's
hub id and revision instead of the local cache path. Stops if a packed file (safetensors: its header) holds an identifying
string, or a notebook holds outputs.

  .venv/bin/python scripts/build_release_zip.py
"""
import json, re, shutil, subprocess, sys, zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
REL = ROOT / "release"
sys.path.insert(0, str(REL))
from screener.model import BASE_MODELS  # noqa: E402

RUNS = {f"PicoJev-0.8B_seed{s}": f"0.8B_cochrane_lr0.0001_dta_cont_seed{s}" for s in (1, 2, 3)}
RUNS |= {f"PicoJev-{s}_seed1": f"{s}_cochrane_lr0.0001_dta_cont_seed1" for s in ("4B", "9B")}
IDENTITY = re.compile(rb"josh|oehms|/home/|/tmp/|\btum\b|munich|\blrz\b|primeline|decision-model-screener|small-decision-models|"
                      rb"[\w.]+@[\w-]+\.[a-z]{2,}|hf_[A-Za-z0-9]{20}|sk-or-", re.I)   # primeline: our server

for name, run in RUNS.items():
    out, src = REL / "weights" / name, ROOT / "runs/final" / run / "adapter"
    if not (out / "adapter_model.safetensors").exists():
        out.mkdir(parents=True, exist_ok=True)
        config = json.loads((src / "adapter_config.json").read_text())
        config["base_model_name_or_path"], config["revision"] = BASE_MODELS[name.split("-")[1].split("_")[0]]
        (out / "adapter_config.json").write_text(json.dumps(config, indent=2) + "\n")
        shutil.copyfile(src / "adapter_model.safetensors", out / "adapter_model.safetensors")

code = subprocess.check_output(["git", "ls-files", "-co", "--exclude-standard", "."], cwd=REL, text=True).split("\n")
code = sorted(f for f in code if f and (REL / f).exists())
weights = sorted(str(f.relative_to(REL)) for n in RUNS for f in (REL / "weights" / n).iterdir())
for f in code + weights:
    with (REL / f).open("rb") as fh:   # safetensors: 8 bytes header length, then the header
        head = fh.read(int.from_bytes(fh.read(8), "little")) if f.endswith(".safetensors") else fh.read()
    assert not IDENTITY.search(head), f"{f}: identifying string {IDENTITY.search(head)}"
    if f.endswith(".ipynb"):
        assert not any(c.get("outputs") or c.get("execution_count") for c in json.loads(head)["cells"]), f"{f}: has outputs"
for path, files in ((ROOT / "screener-release-code.zip", code), (ROOT / "screener-release.zip", code + weights)):
    tmp = path.with_suffix(".tmp")
    with zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED, compresslevel=1) as z:
        for f in files:
            z.write(REL / f, f"screener-release/{f}")
    tmp.replace(path)
    print(f"{path.name}: {len(files)} files, {path.stat().st_size / 1e6:.1f} MB")
