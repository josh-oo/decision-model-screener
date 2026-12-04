"""Check the uploaded adapters (josh-oo/screener-<size>) against the paper's numbers (user, 2026-12-03).

A fresh download (own cache dir, force_download) of each repo at its current commit, merged onto the pinned OneJev base
as runs/final was, then scored in vLLM with scripts/score_vllm.py (same settings) on a sample of test reviews. Compared
with the cached scores of the reported run (runs/final/<run>/vllm/<split>_scores.jsonl), from which the paper tables are
computed: per-record P(include) and per-review MAP / WSS@95% / TNR@95% at both label levels. The adapters on HF are
seed 1 (0.8B: seed 1 of the 3 the paper averages), so the 0.8B check is against seed 1.

  .venv/bin/python scripts/hf_verify.py download|sample|merge|compare   (runs/hf-verify.sh runs all steps)
"""
import hashlib, json, os, shutil, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "runs/hf_verify"
SIZES = ("0.8B", "4B", "9B")
RUN = "{}_cochrane_lr0.0001_dta_cont_seed1"
SAMPLE = {"test": 3, "test_other": 3}   # reviews per split, numpy default_rng(0) over the sorted review ids


def sha(f):
    h = hashlib.sha256()
    with open(f, "rb") as fh:
        for b in iter(lambda: fh.read(1 << 24), b""):
            h.update(b)
    return h.hexdigest()


def download():
    from huggingface_hub import HfApi, snapshot_download
    rec = {}
    for s in SIZES:
        repo = f"josh-oo/screener-{s}"
        info = HfApi().model_info(repo)
        d = snapshot_download(repo, revision=info.sha, cache_dir=str(OUT / "hf_cache"), force_download=True)
        a, b = sha(Path(d) / "adapter_model.safetensors"), sha(ROOT / "runs/final" / RUN.format(s) / "adapter/adapter_model.safetensors")
        rec[s] = {"repo": repo, "commit": info.sha, "private": info.private, "path": d, "adapter_sha256": a,
                  "same_as_runs_final": a == b}
        run = OUT / RUN.format(s)
        run.mkdir(parents=True, exist_ok=True)
        link = run / "adapter"
        if link.is_symlink() or link.exists():
            link.unlink()
        link.symlink_to(d)
        print(s, json.dumps(rec[s]), flush=True)
    (OUT / "download.json").write_text(json.dumps(rec, indent=2))


def sample():
    import numpy as np
    src, dst = ROOT / "data/release/rows/benchmark", OUT / "data/rows/benchmark"
    dst.mkdir(parents=True, exist_ok=True)
    chosen = {}
    for split, k in SAMPLE.items():
        meta = [json.loads(l) for l in open(src / f"{split}.meta.jsonl")]
        rows = open(src / f"{split}.jsonl").read().splitlines()
        ids = sorted({m["review_id"] for m in meta})
        keep = set(np.random.default_rng(0).choice(ids, k, replace=False).tolist())
        chosen[split] = sorted(keep)
        idx = [i for i, m in enumerate(meta) if m["review_id"] in keep]
        (dst / f"{split}.jsonl").write_text("".join(rows[i] + "\n" for i in idx))
        (dst / f"{split}.meta.jsonl").write_text("".join(json.dumps(meta[i]) + "\n" for i in idx))
        print(split, sorted(keep), len(idx), "records")
    (OUT / "sample.json").write_text(json.dumps(chosen, indent=2))


def merge():
    os.environ["SCREENER_RUNS"] = str(OUT)
    sys.path.insert(0, str(ROOT / "release"))
    from screener import model
    rec = {}
    for s in SIZES:
        run = RUN.format(s)
        base = model.base_model(s)   # pinned snapshot in the normal HF cache (HF_HUB_OFFLINE=1)
        assert base == json.loads((ROOT / "runs/final" / run / "args.json").read_text())["model"], base
        out = model.merge(run, base)
        a, b = sha(out / "model.safetensors") if (out / "model.safetensors").exists() else None, None
        ref = ROOT / "runs/final" / run / "merged/adapter/model.safetensors"
        if a and ref.exists():
            b = sha(ref)
        rec[s] = {"merged": str(out), "sha256": a, "same_as_runs_final": a == b if a else "sharded, not compared"}
        print(s, json.dumps(rec[s]), flush=True)
    (OUT / "merge.json").write_text(json.dumps(rec, indent=2))


def compare():
    import numpy as np
    import pandas as pd
    sys.path.insert(0, str(ROOT / "release"))
    from screener.metrics import per_review
    lines = ["# HF adapters vs the reported runs (sample of test reviews)", ""]
    for f in ("download.json", "merge.json", "sample.json"):
        lines += [f"## {f}", "```", (OUT / f).read_text().strip(), "```", ""]
    rows = []
    for s in SIZES:
        run = RUN.format(s)
        for split in SAMPLE:
            new = pd.read_json(OUT / run / "vllm" / f"{split}_scores.jsonl", lines=True)
            old = pd.read_json(ROOT / "runs/final" / run / "vllm" / f"{split}_scores.jsonl", lines=True)
            old = old[old.review_id.isin(new.review_id.unique())]
            m = new.merge(old[["review_id", "record_id", "p"]], on=["review_id", "record_id"], suffixes=("", "_paper"))
            assert len(m) == len(new) == len(old), (s, split, len(m), len(new), len(old))
            dp = (m.p - m.p_paper).abs()
            lines.append(f"{s} {split}: {len(m)} records, max |dp| {dp.max():.2e}, mean |dp| {dp.mean():.2e}, "
                         f"Spearman {m.p.rank().corr(m.p_paper.rank()):.6f}")
            a = per_review(new).set_index(["level", "metric", "review_id"]).value
            b = per_review(old).set_index(["level", "metric", "review_id"]).value
            for k in a.index:
                if k[1] in ("MAP", "WSS@95%", "TNR@95%"):
                    rows.append({"size": s, "split": split, "level": k[0], "metric": k[1], "review_id": k[2],
                                 "hf": round(a[k], 2), "paper_run": round(b[k], 2), "diff": round(a[k] - b[k], 3)})
    t = pd.DataFrame(rows)
    t.to_csv(OUT / "per_review.csv", index=False)
    lines += ["", f"Per-review metrics: {len(t)} values, max |diff| {t['diff'].abs().max():.3f} points "
              f"(per_review.csv)", "", t.groupby(["size", "level", "metric"])[["hf", "paper_run"]].mean().round(2).to_string()]
    (OUT / "report.md").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    {"download": download, "sample": sample, "merge": merge, "compare": compare}[sys.argv[1]]()
