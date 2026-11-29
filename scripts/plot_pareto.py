"""Speed vs quality (paper/NOTES.md E4), draft: CLEF TAR 2019 Intervention test (20 reviews), final models scored once
with vLLM (fp32 readout), pyramid designs from scripts/pyramid.py (thresholds fitted on val, applied once).

x = records per second on one GPU (RTX PRO 6000 Blackwell Max-Q), log scale: for a single model the mean over reviews
of its per-review vLLM speed; for a pyramid design the test records / its GPU seconds (MedCPT stage not counted).
Pyramid designs: only those keeping >= 95% of the abstract-level includes on val (LORO).
y = MAP and TNR@95% at abstract and content level (macro over reviews; 0.8B = mean over 3 seeds).
API systems (Jev zero-shot with our models' request, FINDINGS entry 40; LGAR re-run, entry 28) and the retrieval baselines
(MedCPT bi-encoder, BM25; entry 27) run on other hardware or need no GPU: horizontal reference lines, same records.
Untrained base models (OneJev 1.0 without fine-tuning, runs/score-base.sh, scripts/base_report.py): hollow circles,
joined to the fine-tuned model of the same size; x = their own per-review vLLM speed.

  .venv/bin/python scripts/plot_pareto.py   -> paper/figures/pareto_test.{pdf,png}
"""
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import matplotlib.ticker  # noqa: E402
import pandas as pd  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "paper/figures"
OUT.mkdir(parents=True, exist_ok=True)
SPLIT, N = "test", 41_996

TEXT, TEXT2, GRID = "#191919", "#666666", "#e6e6e6"
COLOR = {"0.8B": "#257de0", "4B": "#f47230", "9B": "#00b894", "pyramid": "#f2a600"}   # categorical slots 1-4, fixed order

allrows = pd.read_csv(ROOT / "results/pyramid/summary.csv")
# only designs that keep >= 95% of the abstract-level includes on val (leave-one-review-out): a filter that drops includes
# keeps MAP high (they land at the bottom) while missing studies, so it must not count as a good trade-off
ok = set(allrows[(allrows.split == "val") & (allrows["sensitivity abstract"] >= 95)].design)
s = allrows[(allrows.split == SPLIT) & allrows.design.isin(ok)].copy()
s["rps"] = N / s["GPU s"]
speed = json.loads((ROOT / f"results/pyramid/speed_{SPLIT}.json").read_text())
base = pd.read_csv(ROOT / "results/base/summary.csv", header=[0, 1], index_col=[0, 1]).loc[SPLIT]
base.columns = [f"{m} {'abstract' if lvl == 'abstract' else 'content'}" for lvl, m in base.columns]
base_speed = json.loads((ROOT / "results/base/speed.json").read_text())[SPLIT]
chosen = {"4B@0.98 -> 9B": "4B→9B"}
OFFSET = {"0.8B": (0, 7, "center"), "4B": (6, 6, "left"), "9B": (-6, 6, "right")}

# reference systems on the same 20 test reviews (macro means, percent)
REF = {  # name: (MAP abs, MAP content, TNR abs, TNR content)
    "Jev (API)": (53.8, 62.0, 72.9, 89.7),
    "LGAR (API)": (56.8, 50.8, 76.8, 89.8),
    "MedCPT": (33.3, 23.2, 62.7, 72.8),
    "BM25": (22.3, 17.0, 39.5, 49.5),
}
PANELS = [("MAP abstract", 0, "MAP, abstract level"), ("MAP content", 1, "MAP, content level"),
          ("TNR@95% abstract", 2, "TNR@95%, abstract level"), ("TNR@95% content", 3, "TNR@95%, content level")]

plt.rcParams.update({"font.size": 8, "axes.edgecolor": TEXT2, "axes.labelcolor": TEXT, "xtick.color": TEXT2,
                     "ytick.color": TEXT2, "font.family": "sans-serif"})
fig, axes = plt.subplots(2, 2, figsize=(7.2, 6.0), sharex=True)
for ax, (col, ri, title) in zip(axes.flat, PANELS):
    ax.set_facecolor("white")
    ax.grid(True, color=GRID, lw=0.6, zorder=0)
    ax.set_axisbelow(True)
    for spine in ("top", "right"):
        ax.spines[spine].set_visible(False)
    # all pyramid designs (faint) and their Pareto frontier (faster and better)
    ax.scatter(s.rps, s[col], s=6, color="#c8c8c8", lw=0, zorder=2, label="pyramid designs (≥ 95% of includes kept on val)")
    f = s.sort_values("rps", ascending=False)
    f = f[f[col] > f[col].cummax().shift(fill_value=-1)]
    ax.plot(f.rps, f[col], color=TEXT2, lw=1.2, zorder=3, label="Pareto frontier")
    # reference lines
    lo = min(s[col].min(), min(v[ri] for v in REF.values()), base[col].min())
    ax.set_ylim(lo - 4, 100)
    gap, last = (100 - lo + 4) * 0.045, None
    for name, vals in sorted(REF.items(), key=lambda kv: kv[1][ri]):   # nudge labels of close lines apart
        ax.axhline(vals[ri], color=TEXT2, lw=0.8, ls=(0, (3, 2)), zorder=1)
        y = vals[ri] if last is None else max(vals[ri], last + gap)
        last = y
        ax.text(1.01, y, name, transform=ax.get_yaxis_transform(), va="center", ha="left",
                fontsize=6.5, color=TEXT2, clip_on=False)
    # single models; untrained base below each, joined by a line (gain from fine-tuning)
    for size in ("0.8B", "4B", "9B"):
        row = s[s.design == size].iloc[0]
        bx, by = base_speed[f"base {size}"], base.loc[f"base {size}", col]
        ax.plot([bx, speed[size]], [by, row[col]], color=COLOR[size], lw=0.9, alpha=0.6, zorder=4)
        ax.scatter(bx, by, s=36, facecolor="white", edgecolor=COLOR[size], lw=1.4, zorder=5)
        ax.scatter(speed[size], row[col], s=46, color=COLOR[size], edgecolor="white", lw=1.2, zorder=5)
        dx, dy, ha = OFFSET[size]
        ax.annotate(size, (speed[size], row[col]), xytext=(dx, dy), textcoords="offset points", ha=ha,
                    fontsize=7.5, color=TEXT, zorder=6)
    for d, lab in chosen.items():
        row = s[s.design == d].iloc[0]
        ax.scatter(row.rps, row[col], s=46, marker="D", color=COLOR["pyramid"], edgecolor="white", lw=1.2, zorder=5)
        ax.annotate(lab, (row.rps, row[col]), xytext=(0, -12), textcoords="offset points", ha="center",
                    fontsize=6.5, color=TEXT, zorder=6)
    ax.set_xscale("log")
    ax.set_xlim(18, 500)
    ax.set_xticks([25, 50, 100, 200, 400], ["25", "50", "100", "200", "400"])
    ax.xaxis.set_minor_locator(matplotlib.ticker.NullLocator())
    ax.set_title(title, fontsize=8.5, color=TEXT, loc="left")
for ax in axes[1]:
    ax.set_xlabel("records per second, one GPU (log scale)")
from matplotlib.lines import Line2D  # noqa: E402
dot = dict(ls="", markeredgecolor="white", markeredgewidth=1.2)
handles = [
    Line2D([], [], marker="o", markersize=7, color=COLOR["0.8B"], label="fine-tuned 0.8B (mean of 3 seeds)", **dot),
    Line2D([], [], marker="o", markersize=7, color=COLOR["4B"], label="fine-tuned 4B", **dot),
    Line2D([], [], marker="o", markersize=7, color=COLOR["9B"], label="fine-tuned 9B", **dot),
    Line2D([], [], marker="o", markersize=6, ls="-", lw=0.9, color="#888888", markerfacecolor="white",
           markeredgecolor="#888888", markeredgewidth=1.4, label="untrained (OneJev 1.0), same size"),
    Line2D([], [], marker="D", markersize=6.5, color=COLOR["pyramid"], label="pyramid 4B → 9B, chosen on val", **dot),
    Line2D([], [], marker="o", markersize=3.5, ls="", color="#c8c8c8",
           label="other pyramid designs (MedCPT / 0.8B / 4B filters; ≥ 95% of includes kept on val)"),
    Line2D([], [], color=TEXT2, lw=1.2, label="Pareto frontier of the pyramid designs"),
    Line2D([], [], color=TEXT2, lw=0.8, ls=(0, (3, 2)), label="reference systems (API or no GPU; same test records)"),
]
fig.legend(handles=handles, loc="lower center", ncol=2, frameon=False, fontsize=7, bbox_to_anchor=(0.5, -0.005),
           columnspacing=1.6, handletextpad=0.5)
fig.suptitle("CLEF TAR 2019 Intervention test (20 reviews): speed vs screening quality", fontsize=9, color=TEXT,
             x=0.02, ha="left")
fig.tight_layout(rect=(0, 0.13, 0.93, 0.97), w_pad=4.5)
for ext in ("pdf", "png"):
    fig.savefig(OUT / f"pareto_test.{ext}", dpi=200, facecolor="white")
print(OUT / "pareto_test.png")
