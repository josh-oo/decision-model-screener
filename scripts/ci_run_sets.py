"""Mean of one or more run sets on the val reviews with a 95% bootstrap CI over reviews (10,000 draws, seed 0).
Same per-review values as scripts/compare_run_sets.py (last step, mean over seeds per review, then over reviews).

  python scripts/ci_run_sets.py 'final/RUN_A_seed{s}' 'final/RUN_B_seed{s}' ... [--seeds 1 2 3]
"""
import argparse, sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
from screening import metrics  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("runs", nargs="+")
ap.add_argument("--seeds", nargs="+", type=int, default=[1, 2, 3])
ap.add_argument("--vllm", action="store_true", help="read runs/<run>/vllm/val_scores.jsonl (as the paper tables)")
args = ap.parse_args()
NAMES = ("MAP", "WSS@95%", "TNR@95%")


def per_review(run):
    f = (ROOT / "runs" / run / "vllm" / "val_scores.jsonl" if args.vllm
         else sorted((ROOT / "runs" / run / "val_scores").glob("step-*.jsonl"))[-1])
    df = pd.read_json(f, lines=True)
    rows = []
    for level in ("abstract", "final"):
        for rid, g in df.groupby("review_id"):
            m = metrics(g.sort_values(["p", "record_id"], ascending=[False, True])[f"label_{level}"].astype(int))
            if m:
                rows += [{"level": level, "review": rid, "metric": k, "v": m[k] * 100} for k in NAMES]
    return pd.DataFrame(rows)


for pat in args.runs:
    s = pd.concat([per_review(pat.format(s=x)) for x in args.seeds]).groupby(["level", "metric", "review"]).v.mean()
    print(f"== {pat} seeds {args.seeds}")
    for level in ("abstract", "final"):
        for k in NAMES:
            v = s[level, k].values
            lo, hi = np.percentile(np.random.default_rng(0).choice(v, (10000, len(v))).mean(1), [2.5, 97.5])
            print(f"{level:8s} {k:8s} {v.mean():5.1f} [{lo:5.1f}, {hi:5.1f}]  n={len(v)}")
