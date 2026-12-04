"""Score histograms per class (includes vs excludes) and the confusion matrix at p = 0.5, per model, on val (17) and
test (20 Intervention), abstract-level labels. Raw model outputs (no prior-shift correction; for the fine-tuned models
that would shift every score by the same logit offset and move the confusion matrix, not the overlap).

Systems: untrained base 0.8B/4B/9B (one run), final fine-tuned 0.8B (seeds 1-3 pooled; counts divided by 3), 4B, 9B
(seed 1), Jev 1.14 (cached responses, test only; labels joined from the fine-tuned score files; no answer -> p = 0).
Histogram: 40 bins even on the logit axis, each class normalised to its own total (share of the class per bin).
Usage: .venv/bin/python scripts/plot_class_hist.py results/calibration/class_hist.png   (+ _confusion.csv)"""
import sys, json
from pathlib import Path
import numpy as np, pandas as pd, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

R = Path("runs/final")
LVL = "label_abstract"; T = 0.5
LO, HI = 1e-4, 1 - 1e-4
EDGES = 1 / (1 + np.exp(-np.linspace(np.log(LO / (1 - LO)), np.log(HI / (1 - HI)), 41)))
TICKS = [1e-4, 1e-3, 0.01, 0.1, 0.5, 0.9, 0.99, 0.999, 0.9999]
C_INC, C_EXC = "#f47230", "#257de0"   # categorical slots 1-2
SPLITS = [("val", "val, 17 reviews"), ("test", "test, 20 Intervention")]
SYSTEMS = [
    ("base 0.8B", ["base_0.8B_seed0"]), ("base 4B", ["base_4B_seed0"]), ("base 9B", ["base_9B_seed0"]),
    ("fine-tuned 0.8B (3 seeds)", [f"0.8B_cochrane_lr0.0001_dta_cont_seed{s}" for s in (1, 2, 3)]),
    ("fine-tuned 4B", ["4B_cochrane_lr0.0001_dta_cont_seed1"]), ("fine-tuned 9B", ["9B_cochrane_lr0.0001_dta_cont_seed1"]),
    ("Jev 1.14 (zero-shot)", None),
]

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
    print(f"Jev: {df.p.isna().sum()} records without an answer -> p = 0")
    return df.fillna({"p": 0.0})

fig, axes = plt.subplots(len(SYSTEMS), 2, figsize=(10, 2.1 * len(SYSTEMS) + 0.8), sharex=True)
conf = []
for c, (split, stitle) in enumerate(SPLITS):
    for r, (name, runs) in enumerate(SYSTEMS):
        ax = axes[r, c]
        if runs is None and split != "test":
            ax.axis("off"); ax.text(0.5, 0.5, f"{name}: no val scores", ha="center", va="center", color="#9c9c9c",
                                    transform=ax.transAxes); continue
        df = (load_jev() if runs is None else
              pd.concat([pd.read_json(R / x / "vllm" / f"{split}_scores.jsonl", lines=True) for x in runs]))
        df = df.dropna(subset=[LVL]); k = len(runs) if runs else 1
        p = np.clip(df.p.to_numpy(float), LO, HI); y = df[LVL].to_numpy(int)
        for cls, col, lab in [(0, C_EXC, "excludes"), (1, C_INC, "includes")]:
            h, _ = np.histogram(p[y == cls], EDGES); h = h / h.sum()
            ax.stairs(h, EDGES, fill=True, color=col, alpha=0.25, lw=0)
            ax.stairs(h, EDGES, color=col, lw=1.8, label=lab)
        ax.axvline(T, color="#666666", lw=1, ls="--")
        tp, fn = int(((p >= T) & (y == 1)).sum() / k), int(((p < T) & (y == 1)).sum() / k)
        fp, tn = int(((p >= T) & (y == 0)).sum() / k), int(((p < T) & (y == 0)).sum() / k)
        conf.append(dict(split=split, system=name, TP=tp, FN=fn, FP=fp, TN=tn, recall=tp / (tp + fn),
                         precision=tp / (tp + fp) if tp + fp else np.nan, flagged=(tp + fp) / (tp + fp + tn + fn)))
        ax.text(0.02, 0.95, f"at p ≥ 0.5:\n        incl  excl\nflag  {tp:>5,} {fp:>6,}\nskip  {fn:>5,} {tn:>6,}\n"
                f"recall {tp / (tp + fn):.0%}", transform=ax.transAxes, va="top", ha="left", fontsize=7.5,
                family="monospace", color="#333333")
        ax.set(xscale="logit", xlim=(LO, HI))
        ax.set_xticks(TICKS, [f"{t:g}" for t in TICKS]); ax.minorticks_off()
        ax.set_title(f"{name} ({stitle})", fontsize=9.5)
        ax.grid(True, axis="x", color="#e5e5e5", lw=0.8); ax.set_axisbelow(True)
        for s in ("top", "right"): ax.spines[s].set_visible(False)
        ax.set_ylim(0, ax.get_ylim()[1] * 1.7)
        if c == 0: ax.set_ylabel("share of class")
h, l = axes[0, 0].get_legend_handles_labels()
fig.legend(h, l, loc="upper center", bbox_to_anchor=(0.5, 0.985), ncol=2, frameon=False, fontsize=9)
for ax in axes[-1]:
    ax.set_xlabel("predicted P(include), logit axis")
fig.suptitle("Score distribution per class, abstract-level labels (CLEF TAR 2019), raw model outputs", fontsize=11, y=1.0)
fig.text(0.5, -0.005, "Each class normalised to its own total. Dashed: p = 0.5; box: confusion matrix there (records; "
         "0.8B: mean over 3 seeds). Scores clipped to [1e-4, 1-1e-4].", ha="center", fontsize=8, color="#666666")
fig.tight_layout(rect=(0, 0, 1, 0.975))
out = Path(sys.argv[1]); fig.savefig(out, dpi=150, bbox_inches="tight")
cf = pd.DataFrame(conf); cf.to_csv(out.with_name(out.stem + "_confusion.csv"), index=False)
print(cf.round(3).to_string(index=False))
