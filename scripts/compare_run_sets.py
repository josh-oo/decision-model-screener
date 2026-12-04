"""Paired comparison of two run sets on the val reviews (per-review metric, mean over seeds, bootstrap over reviews).

  python scripts/compare_run_sets.py --a 'RUN_A_seed{s}' --b 'RUN_B_seed{s}' [--seeds 1 2 3] [--step last]

Reads runs/<run>/val_scores/step-*.jsonl (the last step unless --step), computes each review's metrics at both label
levels with screening.metrics (same ranking as scripts/score_onejev.py: p descending, record_id), averages each
review over the seeds, and reports mean(A), mean(B), mean(A - B) with a 95% bootstrap CI over reviews (10,000 draws)
and the number of reviews where A > B.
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
ap.add_argument("--seeds", nargs="+", type=int, default=[1, 2, 3])
ap.add_argument("--step", default="last", help="step number or last; A:B gives A and B different steps (e.g. 120:last)")
ap.add_argument("--scores", default="val_scores", help="score dir per run, e.g. val_scores_fp32; A:B gives A and B different dirs (fp32 vs bf16 of the same runs)")
args = ap.parse_args()
NAMES = {"MAP": "MAP", "WSS@95%": "WSS@95%", "TNR@95%": "TNR@95%"}


def per_review(run, sdir, step):
    if sdir.startswith("vllm"):   # vLLM scores of the final weights (scripts/score_vllm.py), as the paper tables
        f = ROOT / "runs" / run / sdir / "val_scores.jsonl"
    else:
        files = sorted((ROOT / "runs" / run / sdir).glob("step-*.jsonl"))
        f = files[-1] if step == "last" else ROOT / "runs" / run / sdir / f"step-{int(step):06d}.jsonl"
    df = pd.read_json(f, lines=True)
    rows = []
    for level in ("abstract", "final"):
        for rid, g in df.groupby("review_id"):
            m = metrics(g.sort_values(["p", "record_id"], ascending=[False, True])[f"label_{level}"].astype(int))
            if m:
                rows += [{"level": level, "review": rid, "metric": k, "v": m[k] * 100} for k in NAMES]
    return pd.DataFrame(rows)


def run_set(pat, sdir, step):
    return pd.concat([per_review(pat.format(s=s), sdir, step) for s in args.seeds]).groupby(["level", "metric", "review"]).v.mean()


SA, SB = (args.scores.split(":") + [None])[:2]
SB = SB or SA
STA, STB = args.step.split(":") if ":" in args.step else (args.step, args.step)
A, B = run_set(args.a, SA, STA), run_set(args.b, SB, STB)
rng = np.random.default_rng(0)
print(f"A = {args.a} [{SA}]\nB = {args.b} [{SB}]\nseeds {args.seeds}; mean over seeds per review, then over reviews")
for level in ("abstract", "final"):
    for k in NAMES:
        a, b = A[level, k], B[level, k]
        d = (a - b.reindex(a.index)).values
        boot = rng.choice(d, (10000, len(d))).mean(1)
        lo, hi = np.percentile(boot, [2.5, 97.5])
        print(f"{level:8s} {k:8s} A {a.mean():5.1f}  B {b.mean():5.1f}  A-B {d.mean():+5.1f} "
              f"[{lo:+5.1f}, {hi:+5.1f}]  A>B in {(d > 0).sum()}/{len(d)} reviews")
