"""Score distribution per class on all 31 CLEF TAR 2019 test reviews (test + test_other), untrained base vs final
fine-tuned model per size (appendix figure, user 2026-11-30). Abstract-level labels; raw model outputs.

Systems: untrained OneJev base 0.8B/4B/9B (one run), fine-tuned continued-adapter 0.8B (seeds 1-3 pooled), 4B, 9B.
Histogram: 40 bins even in logit(p) over p in [1e-4, 1-1e-4] (scores outside clipped into the end bins), each class
normalised to its own total, records of all 31 reviews pooled.
Threshold (summary.csv only; not drawn in the figure since 2026-12-01): per model (per seed for the 0.8B) the score keeping 95% of the pooled abstract-level includes of the 17
val reviews (paper/NOTES.md 2026-11-29, as scripts/fixed_threshold_test.py); for the base models the same rule on
their own val scores. Per panel: macro over reviews of abstract-level sensitivity and share of records below the
threshold (0.8B: mean over seeds); fine-tuned numbers asserted equal to results/test_all/fixed_threshold.csv.
  .venv/bin/python scripts/class_hist_test.py
  -> results/class_hist/{summary.csv,hist.csv,preview.png}, paper/{,latex/}figures/class_hist_test.tex
"""
import math
from pathlib import Path
import numpy as np, pandas as pd, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parent.parent
RUNS = ROOT / "runs/final"
OUT = ROOT / "results/class_hist"; OUT.mkdir(parents=True, exist_ok=True)
SIZES = {"0.8B": ("c08", "#1F77B4"), "4B": ("c4", "#FF7F0E"), "9B": ("c9", "#2CA02C")}   # tab10, as Figure 1
SYSTEMS = {("untrained", s): [f"base_{s}_seed0"] for s in SIZES}
SYSTEMS |= {("fine-tuned", "0.8B"): [f"0.8B_cochrane_lr0.0001_dta_cont_seed{i}" for i in (1, 2, 3)],
            ("fine-tuned", "4B"): ["4B_cochrane_lr0.0001_dta_cont_seed1"],
            ("fine-tuned", "9B"): ["9B_cochrane_lr0.0001_dta_cont_seed1"]}
LO, HI, NB = 1e-4, 1 - 1e-4, 40
lg = lambda p: np.log(p / (1 - p))
EDGES = np.linspace(lg(LO), lg(HI), NB + 1)
TICKS = [0.001, 0.1, 0.5, 0.9, 0.999]          # labelled (0.01, 0.99 as minor ticks: labels collided, user 2026-12-01)
MINOR = [0.01, 0.99]


def scores(run, splits):
    return pd.concat(pd.read_json(RUNS / run / "vllm" / f"{s}_scores.jsonl", lines=True) for s in splits)


summ, hists = [], []
for (kind, size), runs in SYSTEMS.items():
    thr, sens, rem, frames = [], [], [], []
    for run in runs:
        v = scores(run, ["val"])
        ps = np.sort(v[v.label_abstract == 1].p.values)[::-1]
        t_ = ps[math.ceil(.95 * len(ps)) - 1]
        t = scores(run, ["test", "test_other"])
        assert len(t) == 82_421 and t.review_id.nunique() == 31, run
        per = [((d.p >= t_)[d.label_abstract == 1].mean(), (d.p < t_).mean()) for _, d in t.groupby("review_id")]
        thr.append(t_); sens.append(100 * np.mean([a for a, _ in per])); rem.append(100 * np.mean([b for _, b in per]))
        frames.append(t)
    t = pd.concat(frames)
    x = lg(np.clip(t.p.to_numpy(float), LO, HI)); y = t.label_abstract.to_numpy(int)
    h = {c: np.histogram(x[y == c], EDGES)[0] / (y == c).sum() for c in (0, 1)}
    hists.append(dict(kind=kind, size=size, exc=h[0], inc=h[1]))
    summ.append(dict(kind=kind, size=size, thresholds=" ".join(f"{a:.4f}" for a in thr), sens_abs=np.mean(sens),
                     removed=np.mean(rem), includes=int(y.sum() / len(runs)), records=int(len(y) / len(runs)),
                     inc_below_001=(t.p[y == 1] < 0.01).mean() * 100))
summ = pd.DataFrame(summ)
ref = pd.read_csv(ROOT / "results/test_all/fixed_threshold.csv").set_index("model")
for size, key in [("0.8B", "0.8B mean"), ("4B", "4B"), ("9B", "9B")]:
    r = summ[(summ.kind == "fine-tuned") & (summ["size"] == size)].iloc[0]
    assert abs(r.sens_abs - ref.loc[key, "sens_abs"]) < 0.06 and abs(r.removed - ref.loc[key, "removed"]) < 0.06, size
summ.to_csv(OUT / "summary.csv", index=False)
pd.DataFrame([dict(kind=d["kind"], size=d["size"], bin=i, logit_lo=EDGES[i], logit_hi=EDGES[i + 1],
                   share_exc=d["exc"][i], share_inc=d["inc"][i]) for d in hists for i in range(NB)]
             ).to_csv(OUT / "hist.csv", index=False)
print(summ.round(2).to_string(index=False))
YMAX = math.ceil(max(max(d["exc"].max(), d["inc"].max()) for d in hists) * 10) / 10

# --- preview (matplotlib, same layout) ----------------------------------------------------------------------------
fig, axes = plt.subplots(2, 3, figsize=(12, 5.2), sharex=True, sharey=True)
for d, (_, r) in zip(hists, summ.iterrows()):
    ax = axes[0 if d["kind"] == "untrained" else 1, list(SIZES).index(d["size"])]
    col = SIZES[d["size"]][1]
    ax.stairs(d["exc"], EDGES, fill=True, color="#999999", alpha=.35); ax.stairs(d["exc"], EDGES, color="#666666")
    ax.stairs(d["inc"], EDGES, fill=True, color=col, alpha=.3); ax.stairs(d["inc"], EDGES, color=col, lw=1.6)
    ax.set_title(f"{d['kind']} {d['size']}", fontsize=9)
    ax.set_xticks(lg(np.array(TICKS)), [f"{v:g}" for v in TICKS]); ax.set_xticks(lg(np.array(MINOR)), minor=True); ax.set_xlim(EDGES[0], EDGES[-1]); ax.set_ylim(0, YMAX)
fig.tight_layout(); fig.savefig(OUT / "preview.png", dpi=130)

# --- figure: pgfplots, 2 rows (untrained / fine-tuned) x 3 sizes ----------------------------------------------------
def steps(hh):
    return " ".join(f"({EDGES[i]:.3f},{hh[i]:.4f})" for i in range(NB)) + f" ({EDGES[-1]:.3f},{hh[-1]:.4f})"

xt = ",".join(f"{lg(v):.3f}" for v in TICKS); xl = ",".join(f"{v:g}" for v in TICKS)
xm = ",".join(f"{lg(v):.3f}" for v in MINOR)
tex = ["% Score distribution per class, all 31 CLEF TAR 2019 test reviews, untrained vs fine-tuned per size.",
       "% Generated by scripts/class_hist_test.py from cached per-record scores; do not edit by hand.",
       "% Needs pgfplots + groupplots; colors as in Figure 1 (pareto_test.tex): includes in the size color, excludes gray.",
       "\\definecolor{c08}{HTML}{1F77B4}\\definecolor{c4}{HTML}{FF7F0E}\\definecolor{c9}{HTML}{2CA02C}",
       "\\definecolor{cexc}{HTML}{999999}\\definecolor{cthr}{HTML}{333333}",
       "\\definecolor{cgrid}{HTML}{E6E6E6}\\definecolor{ctext}{HTML}{666666}",
       "\\begin{tikzpicture}",
       "\\begin{groupplot}[group style={group size=3 by 2, horizontal sep=0.35cm, vertical sep=0.9cm,",
       "  xticklabels at=edge bottom, yticklabels at=edge left},",
       f"  width=0.32\\textwidth, height=0.19\\textwidth, xmin={EDGES[0]:.3f}, xmax={EDGES[-1]:.3f}, ymin=0, ymax={YMAX},",
       f"  xtick={{{xt}}}, xticklabels={{{xl}}}, minor xtick={{{xm}}}, grid=major, grid style={{cgrid, line width=0.4pt}},",
       "  axis x line*=bottom, axis y line*=left, axis line style={ctext}, tick style={ctext},",
       "  ticklabel style={font=\\scriptsize, color=ctext}, title style={font=\\small, at={(0,1)}, anchor=south west},",
       "  label style={font=\\small}, every axis plot/.append style={no marks, const plot mark left}, clip=true]"]
order = [("untrained", s) for s in SIZES] + [("fine-tuned", s) for s in SIZES]
for i, key in enumerate(order):
    d = next(h for h in hists if (h["kind"], h["size"]) == key)
    r = summ[(summ.kind == key[0]) & (summ["size"] == key[1])].iloc[0]
    c = SIZES[key[1]][0]
    opts = [f"title={{{key[0].capitalize()} {key[1]}}}"]
    if i % 3 == 0: opts.append("ylabel={share of class}")
    if i >= 3: opts.append("xlabel={$p(\\text{include})$}")
    tex.append(f"\\nextgroupplot[{', '.join(opts)}]")
    tex.append(f"\\addplot[draw=none, fill=cexc, fill opacity=0.35, forget plot] coordinates {{{steps(d['exc'])}}} \\closedcycle;")
    tex.append(f"\\addplot[cexc!70!black, line width=0.6pt] coordinates {{{steps(d['exc'])}}};")
    tex.append(f"\\addplot[draw=none, fill={c}, fill opacity=0.3, forget plot] coordinates {{{steps(d['inc'])}}} \\closedcycle;")
    tex.append(f"\\addplot[{c}, line width=1pt] coordinates {{{steps(d['inc'])}}};")
tex.append("\\end{groupplot}")
# key drawn by hand above the middle panel (a legend inside a panel covered the histograms; legend-to-name did not
# render; user 2026-12-01): gray = excludes, the three size colors = includes
sq = lambda c, o: f"\\tikz\\fill[{c}, fill opacity={o}, draw={c}] (0,0) rectangle (0.22,0.22);"
key = (f"{sq('cexc', 0.35)}~excludes\\hspace{{0.5cm}}{sq('c08', 0.3)}\\,{sq('c4', 0.3)}\\,{sq('c9', 0.3)}"
       f"~includes (color of the model size)")
tex.append(f"\\node[anchor=south, font=\\scriptsize, text=ctext] at ([yshift=0.15cm]group c2r1.outer north) {{{key}}};")
tex.append("\\end{tikzpicture}")
tex.append("")
for d_ in ("paper/figures", "paper/latex/figures"):
    (ROOT / d_ / "class_hist_test.tex").write_text("\n".join(tex))
