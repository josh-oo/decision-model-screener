"""Review-wise prior correction of val scores, on top of the global prior shift (runs/dev/priorshift).
  em:     each review's include share estimated from its own unlabeled scores (EM prior adjustment, Saerens et al. 2002),
          logits shifted from the global target share to that estimate. No labels: valid for zero-shot screening.
  oracle: shifted to the review's true abstract-level include share. Uses labels: upper bound only, not a result.
Within a review the ranking is unchanged, so per-review MAP/WSS/TNR are unchanged.
Reports per-review calibration and threshold metrics (mean over reviews, then over 3 seeds) and the estimated vs true
number of includes per review. Usage: python scripts/review_prior.py"""
import json
from pathlib import Path
import numpy as np, pandas as pd
R = Path("runs")
PI0 = float(np.mean([json.loads(l)["target"]["yes"] for l in open("data/dev/natural/rows/dta_natural/train.jsonl")]))
SETS = [("1:1", "1to1"), ("1:3", "1to3"), ("natural", "natural")]
def logit(p): p = np.clip(p, 1e-12, 1 - 1e-12); return np.log(p / (1 - p))
def sig(z): return 1 / (1 + np.exp(-z))
def em_prior(p, pi0, it=200):
    pi = pi0
    for _ in range(it):
        q = sig(logit(p) + logit(pi) - logit(pi0)); new = q.mean()
        if abs(new - pi) < 1e-8: break
        pi = new
    return pi
def f1(p, y, t):
    f = p >= t; tp = (f & (y == 1)).sum()
    return 2 * tp / (f.sum() + y.sum())
def cal(p, y):  # O/E and calibration-in-the-large (slope fixed at 1)
    lp = logit(p); a = 0.0
    for _ in range(50):
        q = sig(lp + a); a -= (q - y).sum() / max((q * (1 - q)).sum(), 1e-12)
    return y.sum() / p.sum(), a
rows, counts = [], []
for name, key in SETS:
    for s in (1, 2, 3):
        f = sorted((R / f"dev/priorshift/{key}_seed{s}/val_scores").glob("*.jsonl"))[-1]
        df = pd.read_json(f, lines=True)
        for rid, g in df.groupby("review_id"):
            p, lp = g.p.to_numpy(float), logit(g.p.to_numpy(float))
            ya = g.label_abstract.to_numpy(int)
            pi_em = em_prior(p, PI0); pi_or = ya.mean()
            ver = {"global": p, "em": sig(lp + logit(pi_em) - logit(PI0)),
                   "oracle": sig(lp + logit(max(pi_or, 1e-6)) - logit(PI0))}
            counts.append(dict(setting=name, seed=s, review=rid, n=len(p), true=ya.sum(),
                               **{f"sum_p_{k}": v.sum() for k, v in ver.items()}, pi_em=pi_em))
            for lvl in ("abstract", "final"):
                y = g[f"label_{lvl}"].to_numpy(float)
                if np.isnan(y).any() or y.sum() == 0: continue
                for k, v in ver.items():
                    oe, citl = cal(v, y)
                    rows.append(dict(setting=name, seed=s, level=lvl, version=k, review=rid, OE=oe, absCITL=abs(citl),
                                     brier=np.mean((v - y) ** 2), F1_05=f1(v, y, .5), F1_02=f1(v, y, .2), F1_01=f1(v, y, .1)))
d = pd.DataFrame(rows)
pd.set_option("display.width", 250)
agg = d.groupby(["level", "setting", "version", "seed"], sort=False).agg(
    OE_median=("OE", "median"), OE_logsd=("OE", lambda x: np.std(np.log(x))), absCITL=("absCITL", "mean"),
    brier=("brier", "mean"), F1_05=("F1_05", "mean"), F1_02=("F1_02", "mean"), F1_01=("F1_01", "mean"))
agg = agg.groupby(level=[0, 1, 2], sort=False).mean()
for c in ["brier", "F1_05", "F1_02", "F1_01"]: agg[c] *= 100
print("per review, mean over reviews then seeds (brier, F1 x100); OE_logsd = spread of log O/E across reviews")
print(agg.round(3).to_string())
c = pd.DataFrame(counts)
print("\nincludes per review (abstract level), seed 1:")
c1 = c[c.seed == 1].copy()
for k in ("global", "em", "oracle"): c1[k] = c1[f"sum_p_{k}"].round(0).astype(int)
print(c1.pivot_table(index="review", columns="setting", values=["true", "global", "em"]).astype(int).to_string())
print("\nmean |log(sum p / true)| over reviews and seeds:")
for k in ("global", "em"):
    c[f"err_{k}"] = np.abs(np.log(c[f"sum_p_{k}"] / c.true.clip(lower=0.5)))
print(c.groupby("setting")[["err_global", "err_em"]].mean().round(3).to_string())
