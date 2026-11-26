"""Calibration of cached val score files. Usage: calib.py label=path [label=path ...]"""
import sys, json, numpy as np, pandas as pd

def logit(p):
    p = np.clip(p, 1e-6, 1 - 1e-6); return np.log(p / (1 - p))

def logfit(x, y, slope=True, offset=None, it=50):
    """Logistic regression y ~ a + b*x (or y ~ a + offset). Newton steps."""
    X = np.c_[np.ones_like(x), x] if slope else np.ones((len(x), 1))
    off = np.zeros_like(x) if offset is None else offset
    w = np.zeros(X.shape[1])
    for _ in range(it):
        z = np.clip(X @ w + off, -30, 30); q = 1 / (1 + np.exp(-z))
        H = X.T @ (X * (q * (1 - q))[:, None]) + 1e-9 * np.eye(X.shape[1])
        w -= np.linalg.solve(H, X.T @ (q - y))
    return w

def ece(p, y, bins=10, adaptive=False):
    if adaptive:
        idx = np.array_split(np.argsort(p), bins)
    else:
        b = np.minimum((p * bins).astype(int), bins - 1); idx = [np.where(b == k)[0] for k in range(bins)]
    return sum(len(i) / len(p) * abs(p[i].mean() - y[i].mean()) for i in idx if len(i))

def stats(p, y):
    lp = logit(p)
    a_large = logfit(lp, y, slope=False, offset=lp)[0]   # calibration-in-the-large (intercept with slope fixed at 1)
    a, b = logfit(lp, y)                                  # calibration slope
    pc = np.clip(p, 1e-6, 1 - 1e-6)
    return dict(n=len(p), prev=y.mean(), meanp=p.mean(), OE=y.sum() / p.sum(),
                CITL=a_large, slope=b, brier=np.mean((p - y) ** 2),
                nll=-np.mean(y * np.log(pc) + (1 - y) * np.log(1 - pc)),
                ece=ece(p, y), ece_ad=ece(p, y, 15, True),
                p_gt_05=(p > .5).mean(), prec_05=y[p > .5].mean() if (p > .5).any() else np.nan,
                rec_05=(p[y == 1] > .5).mean())

rows = []
for arg in sys.argv[1:]:
    name, path = arg.split("=", 1)
    df = pd.read_json(path, lines=True)
    for lvl in ["abstract", "final"]:
        d = df.dropna(subset=[f"label_{lvl}"])
        p, y = d.p.to_numpy(float), d[f"label_{lvl}"].to_numpy(float)
        s = stats(p, y)
        per = [stats(g.p.to_numpy(float), g[f"label_{lvl}"].to_numpy(float)) for _, g in d.groupby("review_id") if g[f"label_{lvl}"].sum() > 0]
        s["slope_med_rev"] = np.median([r["slope"] for r in per]); s["OE_med_rev"] = np.median([r["OE"] for r in per])
        rows.append(dict(run=name, level=lvl, **s))
out = pd.DataFrame(rows)
pd.set_option("display.width", 250); pd.set_option("display.max_columns", 30)
print(out.round(3).to_string(index=False))

