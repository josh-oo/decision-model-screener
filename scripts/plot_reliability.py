"""Reliability curves (mean predicted p vs observed include rate) for the DTA stage-2 ratio runs (val, last checkpoint),
raw and after a prior-shift correction.

Prior shift: a model trained at include share pi_train predicts logit(p) offset by logit(pi_train) - logit(pi_target).
Correction: p' = sigmoid(logit(p) - logit(pi_train) + logit(pi_target)). pi_train = include share of the model's stage-2
training rows; pi_target = include share of the natural DTA training rows (all candidates of the 36 CLEF TAR 2018 DTA
topics). Both come from training data only; no val label is used. The natural-ratio model gets no shift.
Corrected score files: runs/dev/priorshift/<setting>_seed<s>/val_scores/<step>.jsonl (run scripts/calibration.py on them).

Records of the 3 seeds pooled; 14 log-spaced bins on p from 1e-5 to 1; bins with < 30 records dropped.
Bins without includes: a down-triangle at the 95% Wilson upper bound, not joined to the curve.
Usage: python scripts/plot_reliability.py out.png"""
import sys, json
from pathlib import Path
import numpy as np, pandas as pd, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

R = Path("runs")
SETTINGS = [  # (key, label, run pattern, stage-2 training rows, colour) - categorical slots 1-3, fixed order
    ("1to1", "1:1", "dev/0.8B_cochrane_dta1to1_seed{s}", "data/dev/rows/dta_1to1/train.jsonl", "#257de0"),
    ("1to3", "1:3 (release)", "0.8B_cochrane_dta_seed{s}", "data/release/rows/dta/train.jsonl", "#f47230"),
    ("natural", "natural", "dev/0.8B_cochrane_dtanatural_seed{s}", "data/dev/natural/rows/dta_natural/train.jsonl", "#00b894"),
]
TARGET_ROWS = "data/dev/natural/rows/dta_natural/train.jsonl"
EDGES = np.logspace(-5, 0, 15); EDGES[0] = 0; MIN_N = 30

def logit(p):
    p = np.clip(p, 1e-12, 1 - 1e-12); return np.log(p / (1 - p))

def share(path):
    y = [json.loads(l)["target"]["yes"] for l in open(path)]
    return float(np.mean(y)), len(y)

def last(run):
    return sorted((R / run / "val_scores").glob("step-*.jsonl"))[-1]

def wilson(k, n, z=1.96):
    p = k / n; d = 1 + z**2 / n
    c = (p + z**2 / (2 * n)) / d; h = z * np.sqrt(p * (1 - p) / n + z**2 / (4 * n**2)) / d
    return c - h, c + h

pi_t, _ = share(TARGET_ROWS)
data = {}
for key, name, pat, rows, col in SETTINGS:
    pi, n = share(rows); off = logit(pi) - logit(pi_t)
    print(f"{name:14s} pi_train={pi:.4f} (n={n})  pi_target={pi_t:.4f}  logit offset={off:.3f}")
    raw, cor = [], []
    for s in (1, 2, 3):
        f = last(pat.format(s=s)); df = pd.read_json(f, lines=True)
        dc = df.copy(); dc["p"] = 1 / (1 + np.exp(-(logit(df.p.to_numpy(float)) - off)))
        out = R / "dev/priorshift" / f"{key}_seed{s}" / "val_scores" / f.name
        out.parent.mkdir(parents=True, exist_ok=True); dc.to_json(out, orient="records", lines=True)
        raw.append(df); cor.append(dc)
    data[key] = (pd.concat(raw), pd.concat(cor))

fig, axes = plt.subplots(2, 2, figsize=(10, 9.4), sharex=True, sharey=True)
rows = []
for r, (version, vlabel) in enumerate([(0, "raw"), (1, "prior-shift corrected")]):
    for c, (lvl, ltitle) in enumerate([("abstract", "abstract-level labels"), ("final", "content-level labels")]):
        ax = axes[r, c]
        ax.plot([1e-5, 1], [1e-5, 1], color="#9c9c9c", lw=1, ls="--", zorder=1, label="perfect calibration")
        for key, name, pat, _, col in SETTINGS:
            df = data[key][version].dropna(subset=[f"label_{lvl}"])
            df = df.assign(bin=pd.cut(df.p, EDGES, labels=False, include_lowest=True))
            g = df.groupby("bin").agg(mp=("p", "mean"), k=(f"label_{lvl}", "sum"), n=("p", "size"))
            g = g[g.n >= MIN_N]
            lo, hi = wilson(g.k.to_numpy(), g.n.to_numpy())
            pos = g.k.to_numpy() > 0
            ax.fill_between(g.mp[pos], lo[pos], hi[pos], color=col, alpha=0.12, lw=0, zorder=2)
            ax.plot(g.mp[pos], (g.k / g.n)[pos], color=col, lw=2, marker="o", ms=6, zorder=3, label=name)
            ax.scatter(g.mp[~pos], hi[~pos], marker="v", s=40, facecolors="white", edgecolors=col, linewidths=1.5, zorder=4)
            for b, x in g.iterrows():
                rows.append(dict(version=vlabel, level=lvl, setting=name, bin=b, mean_p=x.mp, includes=int(x.k), n=int(x.n),
                                 observed=x.k / x.n))
        ax.set(xscale="log", yscale="log", xlim=(1e-5, 1), ylim=(1e-5, 1))
        ax.set_title(f"{ltitle}, {vlabel}", fontsize=11)
        ax.grid(True, which="major", color="#e5e5e5", lw=0.8); ax.set_axisbelow(True)
        for s in ("top", "right"): ax.spines[s].set_visible(False)
        if r == 1: ax.set_xlabel("mean predicted probability (bin)")
        if c == 0: ax.set_ylabel("observed include rate (bin)")
axes[0, 0].legend(frameon=False, loc="upper left", title="DTA stage-2 ratio", title_fontsize=9, fontsize=9)
fig.suptitle("Reliability on CLEF TAR 2019 val (17 reviews), 0.8B, last checkpoint, 3 seeds pooled", fontsize=11)
fig.text(0.5, -0.01, "Correction: logits shifted from each model's stage-2 training include share to the natural DTA share "
         f"({pi_t:.2%}); training data only.\nShaded: 95% Wilson interval. ▽: bin without includes, drawn at its 95% upper bound. "
         "Bins with < 30 records dropped.", ha="center", fontsize=8, color="#666666")
fig.tight_layout()
out = Path(sys.argv[1]); fig.savefig(out, dpi=160, bbox_inches="tight")
pd.DataFrame(rows).to_csv(out.with_suffix(".csv"), index=False)
