"""Does confidence align with failures? Reliability and missed-include curves for the untrained base models, the final
fine-tuned models (continued-adapter recipe) and Jev, on val (17) and test (20 Intervention), abstract-level labels.

Fine-tuned models: prior-shift corrected with a constant from training data only (entry 36): logits shifted from the
include share of the stage-2 rows (data/release/rows/dta) to the natural DTA share. Ranking unchanged. Base models
and Jev: raw (no training prior to correct from). Fine-tuned 0.8B: 3 seeds pooled; 4B, 9B, base: one run.
Jev (typesafe/jev-1.14-20261014, cached responses): test only; labels joined from the fine-tuned score files; a record
without an answer gets p = 0 (lowest score) and is counted.

Rows: (1) reliability, base models; (2) reliability, fine-tuned + Jev; (3) share of includes scored below p
(= recall lost at cutoff p; a curve high on the left means confident misses).
Usage: .venv/bin/python scripts/plot_confidence.py results/calibration/confidence_models.png
  (writes .csv with bin values and _stats.csv with summary numbers next to the png)"""
import sys, json
from pathlib import Path
import numpy as np, pandas as pd, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

R = Path("runs/final")
LVL = "label_abstract"
SPLITS = [("val", "val, 17 reviews"), ("test", "test, 20 Intervention")]
COL = {"0.8B": "#257de0", "4B": "#f47230", "9B": "#00b894", "Jev": "#f2a600"}  # categorical slots 1-4, fixed order
MARK = {"0.8B": "o", "4B": "s", "9B": "^", "Jev": "D"}
EDGES = np.logspace(-5, 0, 15); EDGES[0] = 0; MIN_N = 30; FLOOR = 1e-6

def logit(p):
    p = np.clip(p, 1e-12, 1 - 1e-12); return np.log(p / (1 - p))

def share(path):
    return float(np.mean([json.loads(l)["target"]["yes"] for l in open(path)]))

def wilson(k, n, z=1.96):
    p = k / n; d = 1 + z**2 / n
    c = (p + z**2 / (2 * n)) / d; h = z * np.sqrt(p * (1 - p) / n + z**2 / (4 * n**2)) / d
    return c - h, c + h

OFF = logit(share("data/release/rows/dta/train.jsonl")) - logit(share("data/dev/natural/rows/dta_natural/train.jsonl"))
print(f"prior-shift offset for fine-tuned models: {OFF:.3f}")

def load(runs, split, correct):
    df = pd.concat([pd.read_json(R / r / "vllm" / f"{split}_scores.jsonl", lines=True) for r in runs])
    if correct:
        df["p"] = 1 / (1 + np.exp(-(logit(df.p.to_numpy(float)) - OFF)))
    return df

def load_jev():
    lab = pd.read_json(R / "0.8B_cochrane_lr0.0001_dta_cont_seed1/vllm/test_scores.jsonl", lines=True).drop(columns="p")
    rows = []
    for f in sorted(Path("results/baseline/typesafe_jev-1.14").glob("*.jsonl")):
        for l in open(f):
            r = json.loads(l)
            try: p = float(r["response"]["answers"]["include"]["noul"])
            except (KeyError, TypeError): p = np.nan
            rows.append(dict(review_id=f.stem, record_id=f"pmid:{r['pmid']}", p=p))
    j = pd.DataFrame(rows).drop_duplicates(["review_id", "record_id"], keep="last")
    df = lab.merge(j, on=["review_id", "record_id"], how="left")
    print(f"Jev: {len(df)} records, {df.p.isna().sum()} without an answer -> p = 0")
    return df.fillna({"p": 0.0})

SYSTEMS = [  # (row, key, label, runs, corrected)
    (0, "0.8B", "base 0.8B", ["base_0.8B_seed0"], False),
    (0, "4B", "base 4B", ["base_4B_seed0"], False),
    (0, "9B", "base 9B", ["base_9B_seed0"], False),
    (1, "0.8B", "fine-tuned 0.8B (3 seeds)", [f"0.8B_cochrane_lr0.0001_dta_cont_seed{s}" for s in (1, 2, 3)], True),
    (1, "4B", "fine-tuned 4B", ["4B_cochrane_lr0.0001_dta_cont_seed1"], True),
    (1, "9B", "fine-tuned 9B", ["9B_cochrane_lr0.0001_dta_cont_seed1"], True),
    (1, "Jev", "Jev 1.14 (zero-shot)", None, False),
]

def stats(p, y):
    lp = logit(np.clip(p, FLOOR, 1 - FLOOR)); X = np.c_[np.ones_like(lp), lp]; w = np.zeros(2)
    for _ in range(50):
        q = 1 / (1 + np.exp(-np.clip(X @ w, -30, 30)))
        w -= np.linalg.solve(X.T @ (X * (q * (1 - q))[:, None]) + 1e-9 * np.eye(2), X.T @ (q - y))
    b = np.minimum((p * 10).astype(int), 9)
    ece = sum((b == k).mean() * abs(p[b == k].mean() - y[b == k].mean()) for k in range(10) if (b == k).any())
    pi = p[y == 1]
    return dict(n=len(p), includes=int(y.sum()), mean_p=p.mean(), OE=y.sum() / p.sum(), slope=w[1], ECE=ece,
                brier=np.mean((p - y) ** 2), incl_below_1e3=(pi < 1e-3).mean(), incl_below_1e2=(pi < 1e-2).mean(),
                excl_above_05=(p[y == 0] > 0.5).mean())

fig, axes = plt.subplots(3, 2, figsize=(10, 13.5), sharex=True)
bins, summ = [], []
for c, (split, stitle) in enumerate(SPLITS):
    for r in (0, 1):
        axes[r, c].plot([1e-5, 1], [1e-5, 1], color="#9c9c9c", lw=1, ls="--", zorder=1, label="perfect calibration")
    for row, key, name, runs, corr in SYSTEMS:
        if runs is None and split != "test":
            continue
        df = (load_jev() if runs is None else load(runs, split, corr)).dropna(subset=[LVL])
        p, y = df.p.to_numpy(float), df[LVL].to_numpy(float)
        summ.append(dict(split=split, system=name, corrected=corr, **stats(p, y)))
        ls = "-" if row == 1 else (0, (4, 2))
        # reliability
        ax = axes[row, c]
        d = df.assign(bin=pd.cut(df.p, EDGES, labels=False, include_lowest=True))
        g = d.groupby("bin").agg(mp=("p", "mean"), k=(LVL, "sum"), n=("p", "size"))
        g = g[g.n >= MIN_N]; g["mp"] = g.mp.clip(lower=FLOOR)
        lo, hi = wilson(g.k.to_numpy(), g.n.to_numpy()); pos = g.k.to_numpy() > 0
        ax.fill_between(g.mp[pos], lo[pos], hi[pos], color=COL[key], alpha=0.12, lw=0, zorder=2)
        ax.plot(g.mp[pos], (g.k / g.n)[pos], color=COL[key], lw=2, marker=MARK[key], ms=6, zorder=3, label=name)
        ax.scatter(g.mp[~pos], hi[~pos], marker="v", s=40, facecolors="white", edgecolors=COL[key], linewidths=1.5, zorder=4)
        for b, x in g.iterrows():
            bins.append(dict(split=split, system=name, bin=b, mean_p=x.mp, includes=int(x.k), n=int(x.n), observed=x.k / x.n))
        # share of includes below p
        xs = np.logspace(-6, 0, 200); pi = np.sort(np.clip(p[y == 1], FLOOR, 1))
        axes[2, c].plot(xs, np.searchsorted(pi, xs, side="right") / len(pi), color=COL[key], lw=2, ls=ls, label=name)
    for r, rtitle in enumerate(["base models, raw", "fine-tuned (corrected) + Jev"]):
        ax = axes[r, c]
        ax.set(xscale="log", yscale="log", xlim=(1e-5, 1), ylim=(1e-5, 1), title=f"{rtitle} ({stitle})")
        if c == 0: ax.set_ylabel("observed include rate (bin)")
    ax = axes[2, c]
    ax.set(xscale="log", xlim=(1e-5, 1), ylim=(0, 1), title=f"includes scored below p ({stitle})",
           xlabel="predicted probability p")
    if c == 0: ax.set_ylabel("share of includes with score < p")
    for ax in axes[:, c]:
        ax.grid(True, which="major", color="#e5e5e5", lw=0.8); ax.set_axisbelow(True)
        for s in ("top", "right"): ax.spines[s].set_visible(False)
for r in (0, 1):
    axes[r, 1].legend(frameon=False, loc="upper left", fontsize=8.5)
axes[2, 1].legend(frameon=False, loc="upper left", fontsize=8.5)
fig.suptitle("Confidence vs failures, abstract-level labels (CLEF TAR 2019)", fontsize=12)
fig.text(0.5, -0.015, f"Fine-tuned: logits shifted by −{OFF:.2f} (stage-2 training include share → natural DTA share; "
         "training data only, ranking unchanged). Base and Jev: raw.\nRows 1–2: mean predicted p per log-spaced bin vs "
         "observed include rate; shaded 95% Wilson interval; ▽ bin without includes at its 95% upper bound; bins < 30 "
         "records dropped.\nRow 3: dashed = base, solid = fine-tuned / Jev. Jev scores come in steps of 0.01 "
         "(lowest seen: 0.02).", ha="center", fontsize=8, color="#666666")
fig.tight_layout()
out = Path(sys.argv[1]); out.parent.mkdir(parents=True, exist_ok=True)
fig.savefig(out, dpi=160, bbox_inches="tight")
pd.DataFrame(bins).to_csv(out.with_suffix(".csv"), index=False)
s = pd.DataFrame(summ); s.to_csv(out.with_name(out.stem + "_stats.csv"), index=False)
pd.set_option("display.width", 250); pd.set_option("display.max_columns", 30)
print(s.round(4).to_string(index=False))
