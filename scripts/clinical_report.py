"""Sensitivity / specificity numbers and figures for the clinical summary (reports/clinical/REPORT.md).

Computed from cached val scores only (no API calls, no GPU). 17 CLEF TAR 2019 Intervention val reviews.
Test numbers (Jev only; our models are not yet run on test) come from slides/sens_spec_loo.csv.

Threshold: one global threshold per model, set leave-one-review-out (LOO) on the other 16 reviews to reach the target
pooled abstract-level sensitivity, then applied to the held-out review. Specificity is against abstract-level
non-includes. Sensitivity is reported against abstract-level includes and against finally included studies.
"""
from pathlib import Path

import matplotlib
import numpy as np
import pandas as pd

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "reports/clinical"
OUT.mkdir(parents=True, exist_ok=True)
RUNS = ROOT / "runs"

base = pd.read_json(ROOT / "results/requests__review-criteria__record-title+abstract__label-abstract_else_final__val/scores.jsonl",
                    lines=True)
for c in ("label_abstract", "label_final"):
    base[c] = base[c].fillna(0).astype(int)


def load(path):
    s = pd.read_json(path, lines=True)[["review_id", "record_id", "p"]]
    df = base.merge(s, on=["review_id", "record_id"])
    assert len(df) == len(base), path
    return df


# Colors: reference categorical palette (dataviz skill), gray for the keyword baseline.
MODELS = {
    "Keyword ranking (BM25)": (base.assign(p=base.bm25), "#8a8984"),
    "Jev (commercial, zero-shot)": (base.assign(p=base.jev), "#eb6834"),
    "Ours, small (0.8B)": (load(RUNS / "OneJev-0.8B-cochrane-slot__clefdta2018train__lr1e-4-ep1__seed1/val_scores/step-000120.jsonl"),
                           "#1baf7a"),
    "Ours, large (9B)": (load(RUNS / "OneJev-9B-step423__clefdta2018train__lr1e-4-ep1__seed1/val_scores/step-000120.jsonl"),
                         "#2a78d6"),
}
TARGETS = (90, 95, 97, 99)


def thr_for(df, target):
    p = np.sort(df.loc[df.label_abstract == 1, "p"].values)
    return p[int(np.floor((1 - target / 100) * len(p)))]


def counts(g, t):
    pred = g.p >= t
    ya, yf = g.label_abstract == 1, g.label_final == 1
    return {"tp_a": (pred & ya).sum(), "fn_a": (~pred & ya).sum(), "tn_a": (~pred & ~ya).sum(), "fp_a": (pred & ~ya).sum(),
            "tp_f": (pred & yf).sum(), "fn_f": (~pred & yf).sum(), "tn_f": (~pred & ~yf).sum(), "fp_f": (pred & ~yf).sum(),
            "n": len(g), "flagged": pred.sum()}


def summarise(c):
    s = c.sum()
    return {"sens_abs": 100 * s.tp_a / (s.tp_a + s.fn_a), "sens_final": 100 * s.tp_f / (s.tp_f + s.fn_f),
            "spec": 100 * s.tn_a / (s.tn_a + s.fp_a), "spec_final": 100 * s.tn_f / (s.tn_f + s.fp_f), "to_read": 100 * s.flagged / s.n}


def loo(df, target):
    return pd.DataFrame({rid: counts(g, thr_for(df[df.review_id != rid], target)) | {"thr": thr_for(df[df.review_id != rid], target)}
                         for rid, g in df.groupby("review_id")}).T


def boot(c, n=2000):
    v = pd.DataFrame([summarise(c.iloc[np.random.default_rng(i).integers(0, len(c), len(c))]) for i in range(n)])
    return v.quantile(0.025), v.quantile(0.975)


rows, per_review = [], {}
for name, (df, _) in MODELS.items():
    for t in TARGETS:
        c = loo(df, t)
        s = c.sum()
        r = {"model": name, "target": t, **summarise(c), "missed_abs": s.fn_a, "includes_abs": s.tp_a + s.fn_a,
             "missed_final": s.fn_f, "includes_final": s.tp_f + s.fn_f}
        if t == 95:
            lo, hi = boot(c)
            r |= {f"{k}_lo": lo[k] for k in ("sens_abs", "sens_final", "spec")}
            r |= {f"{k}_hi": hi[k] for k in ("sens_abs", "sens_final", "spec")}
            per_review[name] = c
        rows.append(r)
loo_tab = pd.DataFrame(rows).round(1)
loo_tab.to_csv(OUT / "sens_spec_loo_val.csv", index=False)

# fixed probability cut-off 0.5 (only meaningful for the calibrated fine-tuned models and Jev)
fixed = []
for name, (df, _) in MODELS.items():
    if "BM25" in name:
        continue
    c = pd.DataFrame([counts(g, 0.5) for _, g in df.groupby("review_id")])
    fixed.append({"model": name, **summarise(c), "missed_final": c.fn_f.sum()})
pd.DataFrame(fixed).round(1).to_csv(OUT / "sens_spec_p05_val.csv", index=False)

# per review, best model
best = per_review["Ours, large (9B)"].copy()
best["sens_abs"] = 100 * best.tp_a / (best.tp_a + best.fn_a)
best["sens_final"] = 100 * best.tp_f / (best.tp_f + best.fn_f).replace(0, np.nan)
best["spec"] = 100 * best.tn_a / (best.tn_a + best.fp_a)
best["spec_final"] = 100 * best.tn_f / (best.tn_f + best.fp_f)
best = best.astype(float).round(1)
best.to_csv(OUT / "per_review_9b_val.csv")

print(loo_tab.to_string())
print(pd.DataFrame(fixed).round(1).to_string())
print("prevalence abs", base.label_abstract.mean(), "final", base.label_final.mean(), len(base))

# ---------------------------------------------------------------- AUC (threshold-independent), mean over reviews
LEVEL_COLS = (("label_abstract", "abstract"), ("label_final", "content"))


def auc(p, y):
    r = pd.Series(p).rank().values
    pos, neg = y.sum(), (~y).sum()
    return (r[y].sum() - pos * (pos + 1) / 2) / (pos * neg)


auc_rows = []
for name, (df, _) in MODELS.items():
    for col, lvl in LEVEL_COLS:
        v = [auc(g.p.values, g[col].values == 1) for _, g in df.groupby("review_id") if g[col].sum()]
        auc_rows.append({"model": name, "labels": lvl, "AUC": round(100 * np.mean(v), 1)})
auc_tab = pd.DataFrame(auc_rows)
auc_tab.to_csv(OUT / "auc_val.csv", index=False)
print(auc_tab.to_string())

# ---------------------------------------------------------------- figures (static PNG for markdown, light surface)
plt.rcParams.update({"font.size": 10, "axes.spines.top": False, "axes.spines.right": False, "axes.edgecolor": "#8a8984",
                     "axes.labelcolor": "#0b0b0b", "xtick.color": "#52514e", "ytick.color": "#52514e",
                     "figure.facecolor": "#fcfcfb", "axes.facecolor": "#fcfcfb", "savefig.facecolor": "#fcfcfb"})
GRID = "#e6e5e0"

# 1. Threshold-independent: sensitivity vs specificity over all thresholds, one panel per reference standard
fig, axes = plt.subplots(1, 2, figsize=(9, 4.2), sharey=True)
for ax, (col, lvl) in zip(axes, LEVEL_COLS):
    for name, (df, c) in MODELS.items():
        y = df[col].values == 1
        order = np.argsort(-df.p.values, kind="stable")
        sens = np.cumsum(y[order]) / y.sum()
        spec = 1 - np.cumsum(~y[order]) / (~y).sum()
        a = auc_tab[(auc_tab.model == name) & (auc_tab.labels == lvl)].AUC.iloc[0]
        ax.plot(100 * spec, 100 * sens, color=c, lw=2, label=f"{name}  (AUC {a:.0f})")
    ax.set_xlim(100, 0)
    ax.set_ylim(50, 100.5)
    ax.set_xlabel("Specificity (%)")
    ax.grid(color=GRID, lw=0.8)
    ax.set_title(f"{lvl.capitalize()} level", fontsize=10, loc="left", color="#0b0b0b")
    ax.legend(frameon=False, loc="lower left", fontsize=8)
axes[0].set_ylabel("Sensitivity (%)")
fig.tight_layout()
fig.savefig(OUT / "fig1_tradeoff.png", dpi=160)
plt.close(fig)

# 2. Per review, large model at the fixed threshold: sensitivity and specificity, one panel per reference standard
b = best.sort_values("spec")
fig, axes = plt.subplots(1, 2, figsize=(9.6, 4.8), sharey=True)
y = np.arange(len(b))
for ax, (sk, pk, lvl) in zip(axes, (("sens_abs", "spec", "Abstract level"), ("sens_final", "spec_final", "Content level"))):
    ax.hlines(y, b[pk], b[sk].fillna(b[pk]), color=GRID, lw=2)
    ax.plot(b[pk], y, "o", ms=6, color="#8a8984", label="Specificity")
    ax.plot(b[sk], y, "o", ms=6, color="#2a78d6", label="Sensitivity")
    ax.set_xlim(0, 103)
    ax.set_xlabel("%")
    ax.grid(axis="x", color=GRID, lw=0.8)
    ax.set_title(lvl, fontsize=10, loc="left", color="#0b0b0b")
axes[0].set_yticks(y, [f"doi.org/10.1002/14651858.{i}  (n={int(n):,})" for i, n in zip(b.index, b.n)], fontsize=7.5)
axes[1].legend(frameon=False, loc="lower left", fontsize=9)
fig.tight_layout()
fig.savefig(OUT / "fig2_per_review.png", dpi=160, bbox_inches="tight")
plt.close(fig)

# ---------------------------------------------------------------- ranking metrics, both label levels
import sys  # noqa: E402
sys.path.insert(0, str(ROOT / "src"))
import screening as S  # noqa: E402

rank_rows = []
for name, (df, _) in MODELS.items():
    tb = ["bm25", "record_id"] if "Jev" in name else ["record_id"]
    for col, lvl in (("label_abstract", "abstract"), ("label_final", "content")):
        per = []
        for _, g in df.groupby("review_id"):
            m = S.metrics(g.sort_values(["p", *tb], ascending=[False] + [t == "record_id" for t in tb])[col])
            if m:
                per.append(m)
        m = pd.DataFrame(per).mean() * 100
        rank_rows.append({"model": name, "labels": lvl, "reviews": len(per), **m.round(1).to_dict()})
rank = pd.DataFrame(rank_rows)
rank.to_csv(OUT / "ranking_metrics_val.csv", index=False)
print(rank.to_string())

# thresholds actually used (leave-one-review-out, 95% target)
for name, c in per_review.items():
    print("thr95", name, round(c.thr.astype(float).min(), 3), round(c.thr.astype(float).max(), 3))

# ---------------------------------------------------------------- per-level thresholds (no mixing of levels)
# Abstract-level results: cut-off set (LOO) on abstract-level includes. Content-level results: cut-off set (LOO) on
# finally included studies. Specificity at each level against that level's non-includes.
def thr_lvl(df, target, col):
    p = np.sort(df.loc[df[col] == 1, "p"].values)
    return p[int(np.floor((1 - target / 100) * len(p)))]


def loo_lvl(df, target, col):
    out = {}
    for rid, g in df.groupby("review_id"):
        t = thr_lvl(df[df.review_id != rid], target, col)
        y, pred = g[col].values == 1, g.p.values >= t
        out[rid] = {"tp": (pred & y).sum(), "fn": (~pred & y).sum(), "tn": (~pred & ~y).sum(), "fp": (pred & ~y).sum(),
                    "n": len(g), "flagged": pred.sum(), "thr": t}
    return pd.DataFrame(out).T


lvl_rows, lvl_per_review = [], {}
for name, (df, _) in MODELS.items():
    for col, lvl in LEVEL_COLS:
        for t in TARGETS:
            c = loo_lvl(df, t, col)
            s_ = c.sum()
            lvl_rows.append({"model": name, "labels": lvl, "target": t, "sens": 100 * s_.tp / (s_.tp + s_.fn),
                             "spec": 100 * s_.tn / (s_.tn + s_.fp), "to_read": 100 * s_.flagged / s_.n,
                             "missed": s_.fn, "includes": s_.tp + s_.fn,
                             "thr_min": c.thr.astype(float).min(), "thr_max": c.thr.astype(float).max()})
            if t == 95 and "9B" in name:
                lvl_per_review[lvl] = c
lvl_tab = pd.DataFrame(lvl_rows)
lvl_tab.round(3).to_csv(OUT / "sens_spec_per_level_val.csv", index=False)
print(lvl_tab.round(1).to_string())
pr = pd.concat({lvl: c for lvl, c in lvl_per_review.items()}, axis=1)
pr.to_csv(OUT / "per_review_9b_per_level_val.csv")
for lvl, c in lvl_per_review.items():
    c = c.astype(float)
    print(lvl, pd.DataFrame({"sens": 100 * c.tp / (c.tp + c.fn), "spec": 100 * c.tn / (c.tn + c.fp), "fn": c.fn}).round(1).to_string())


# per-review figure with per-level cut-offs (overwrites the earlier fig2)
pl = {lvl: c.astype(float) for lvl, c in lvl_per_review.items()}
for c in pl.values():
    c["sens"] = 100 * c.tp / (c.tp + c.fn).replace(0, np.nan)
    c["spec"] = 100 * c.tn / (c.tn + c.fp)
order = pl["content"].sort_values("spec").index
fig, axes = plt.subplots(1, 2, figsize=(9.6, 4.8), sharey=True)
yy = np.arange(len(order))
for ax, lvl in zip(axes, ("abstract", "content")):
    c = pl[lvl].loc[order]
    ax.hlines(yy, c.spec, c.sens.fillna(c.spec), color=GRID, lw=2)
    ax.plot(c.spec, yy, "o", ms=6, color="#8a8984", label="Specificity")
    ax.plot(c.sens, yy, "o", ms=6, color="#2a78d6", label="Sensitivity")
    ax.set_xlim(0, 103)
    ax.set_xlabel("%")
    ax.grid(axis="x", color=GRID, lw=0.8)
    ax.set_title(f"{lvl.capitalize()} level", fontsize=10, loc="left", color="#0b0b0b")
axes[0].set_yticks(yy, [f"doi.org/10.1002/14651858.{i}  (n={int(n):,})" for i, n in zip(order, pl["content"].loc[order].n)], fontsize=7.5)
axes[0].legend(frameon=False, loc="lower left", fontsize=9)
fig.tight_layout()
fig.savefig(OUT / "fig2_per_review.png", dpi=160, bbox_inches="tight")
plt.close(fig)
