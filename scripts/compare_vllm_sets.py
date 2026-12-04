"""Paired comparison of two run sets on vLLM score files (same method as compare_run_sets.py).

  python scripts/compare_vllm_sets.py --a 'final/RUN_A_seed{s}' --b 'final/RUN_B_seed{s}' --split test [--seeds 1 2 3]

Reads runs/<run>/vllm/<split>_scores.jsonl, computes each review's MAP, WSS@95%, TNR@95% at both label levels
(ranking p descending, record_id), averages each review over the seeds, and reports mean(A), mean(B), mean(A - B)
with a 95% bootstrap CI over reviews (10,000 draws) and the number of reviews where A > B. Checks that A and B
scored the same records.
"""
import argparse, sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
from screening import metrics  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("--a", required=True); ap.add_argument("--b", required=True)
ap.add_argument("--split", default="val")
ap.add_argument("--seeds", nargs="+", type=int, default=[1, 2, 3])
args = ap.parse_args()
KEYS = ("MAP", "WSS@95%", "TNR@95%")


def load(run):
    return pd.read_json(ROOT / "runs" / run / "vllm" / f"{args.split}_scores.jsonl", lines=True)


def per_review(df):
    rows = []
    for level in ("abstract", "final"):
        for rid, g in df.groupby("review_id"):
            m = metrics(g.sort_values(["p", "record_id"], ascending=[False, True])[f"label_{level}"].astype(int))
            if m:
                rows += [{"level": level, "review": rid, "metric": k, "v": m[k] * 100} for k in KEYS]
    return pd.DataFrame(rows)


dfs = {s: (load(args.a.format(s=s)), load(args.b.format(s=s))) for s in args.seeds}
for s, (a, b) in dfs.items():
    assert set(zip(a.review_id, a.record_id)) == set(zip(b.review_id, b.record_id)), f"different records, seed {s}"
A = pd.concat([per_review(a) for a, _ in dfs.values()]).groupby(["level", "metric", "review"]).v.mean()
B = pd.concat([per_review(b) for _, b in dfs.values()]).groupby(["level", "metric", "review"]).v.mean()
n = len(next(iter(dfs.values()))[0])
rng = np.random.default_rng(0)
print(f"A = {args.a}\nB = {args.b}\nsplit {args.split} ({n} records, same in A and B); seeds {args.seeds}")
for level in ("abstract", "final"):
    for k in KEYS:
        a, b = A[level, k], B[level, k]
        d = (a - b.reindex(a.index)).values
        lo, hi = np.percentile(rng.choice(d, (10000, len(d))).mean(1), [2.5, 97.5])
        print(f"{level:8s} {k:8s} A {a.mean():5.1f}  B {b.mean():5.1f}  A-B {d.mean():+5.1f} "
              f"[{lo:+5.1f}, {hi:+5.1f}]  A>B in {(d > 0).sum()}/{len(d)} reviews")
