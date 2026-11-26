"""Threshold metrics (precision, recall, F1, share flagged) of val score files at fixed cutoffs, raw vs prior-shift
corrected (runs/dev/priorshift, scripts/plot_reliability.py). Pooled over the 17 val reviews and mean over reviews;
mean over 3 seeds. 'best F1' uses the cutoff chosen on val itself (oracle, not a valid result).
Usage: python scripts/threshold_metrics.py"""
from pathlib import Path
import numpy as np, pandas as pd
R = Path("runs")
SETS = [("1:1", "dev/0.8B_cochrane_dta1to1_seed{s}", "1to1"), ("1:3", "0.8B_cochrane_dta_seed{s}", "1to3"),
        ("natural", "dev/0.8B_cochrane_dtanatural_seed{s}", "natural")]
def last(run): return sorted((R / run / "val_scores").glob("step-*.jsonl"))[-1]
def prf(p, y, t):
    f = p >= t; tp = (f & (y == 1)).sum()
    pr = tp / f.sum() if f.sum() else 0.0; rc = tp / y.sum()
    return pr, rc, (2 * pr * rc / (pr + rc) if pr + rc else 0.0), f.mean()
def best_f1(p, y):
    o = np.argsort(-p); yy = y[o]; tp = np.cumsum(yy); k = np.arange(1, len(p) + 1)
    return np.max(2 * tp / (k + y.sum()))
rows = []
for name, pat, key in SETS:
    for ver in ("raw", "corrected"):
        for s in (1, 2, 3):
            run = pat.format(s=s) if ver == "raw" else f"dev/priorshift/{key}_seed{s}"
            df = pd.read_json(last(run), lines=True)
            for lvl in ("abstract", "final"):
                d = df.dropna(subset=[f"label_{lvl}"]); p, y = d.p.to_numpy(float), d[f"label_{lvl}"].to_numpy(int)
                r = dict(setting=name, version=ver, seed=s, level=lvl)
                for t in (0.5, 0.1):
                    pr, rc, f1, fl = prf(p, y, t)
                    r |= {f"P@{t}": pr, f"R@{t}": rc, f"F1@{t}": f1, f"flag@{t}": fl}
                    r[f"F1@{t} rev"] = np.mean([prf(g.p.to_numpy(float), g[f"label_{lvl}"].to_numpy(int), t)[2]
                                               for _, g in d.groupby("review_id") if g[f"label_{lvl}"].sum() > 0])
                r["bestF1 (oracle)"] = best_f1(p, y)
                rows.append(r)
out = pd.DataFrame(rows).groupby(["level", "setting", "version"], sort=False).mean(numeric_only=True).drop(columns="seed")
pd.set_option("display.width", 250); pd.set_option("display.max_columns", 30)
print((out * 100).round(1).to_string())
