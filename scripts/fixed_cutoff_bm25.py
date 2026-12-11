"""BM25 (query = review title, the BM25 row of the main table) with a cutoff fixed in advance, next to PicoJev at its
fixed threshold (scripts/fixed_threshold_metrics.py), 31 CLEF TAR 2019 test reviews; boxplots over reviews for the paper.

BM25 scores are not comparable across reviews, so a fixed score cutoff does not transfer. A ranker gets the analogous
rule: keep the top fraction q of every review, with q the smallest value (steps of 0.1 percentage points) that keeps 95%
of the abstract-level includes of the 17 val reviews on average (macro, as the PicoJev rule of paper/NOTES.md
2026-12-09; pooled until then: q = 84.5%). Fixed on val, applied unchanged to the test reviews.
Ranking and ties as everywhere: BM25, then PMID; keep the first ceil(q n) records of a review.
Records: val = scripts/medcpt_rerank.load_split("val") (27,870); test = the same function (41,996, 20 Intervention
reviews) + the 11 other reviews of scripts/medcpt_test_other.py (BM25 column of results/medcpt/test_other_scores.csv).
Same BM25 implementation (rank_bm25 BM25Okapi, screening.tokens) everywhere. Check: TNR@95% per review reproduces the
BM25 row of results/test_all/per_review.csv.

  .venv/bin/python scripts/fixed_cutoff_bm25.py
  -> results/test_all/fixed_cutoff_bm25.csv (macro + CI, as fixed_threshold_metrics.csv),
     fixed_cutoff_per_review.csv (BM25 + PicoJev per review), paper/latex/figures/fixed_cutoff_test.tex
"""
import math, sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import medcpt_rerank as M  # noqa: E402

S = M.S
OUT = ROOT / "results/test_all"
LEVELS = {"abs": "label_abs", "content": "label_content"}
METRICS = ["sens", "spec", "prec", "f1", "removed"]


def ranked(r):
    return r.sort_values(["review", "bm25", "pmid"], ascending=[True, False, True], kind="stable")


val, _ = M.load_split("val")
test, _ = M.load_split("test")
other = pd.read_csv(ROOT / "results/medcpt/test_other_scores.csv", dtype={"pmid": str})
cols = ["review", "pmid", "bm25", "label_abs", "label_content"]
test = pd.concat([test[cols], other[cols]], ignore_index=True)
assert len(val) == 27_870 and val.review.nunique() == 17 and len(test) == 82_421 and test.review.nunique() == 31

# check against the BM25 row of the main table
ref = pd.read_csv(OUT / "per_review.csv").query("system == 'BM25' and metric == 'TNR@95%'")
for (rid, lev), v in ref.set_index(["review_id", "level"]).value.items():
    g = ranked(test[test.review == rid])
    m = S.metrics(g[LEVELS["abs" if lev == "abstract" else "content"]])
    assert abs(m["TNR@95%"] * 100 - v) < 1e-6, (rid, lev, m["TNR@95%"] * 100, v)

# q on val: macro abstract-level recall when keeping the top fraction q of each review
val = ranked(val)
val["pos"] = val.groupby("review").cumcount() + 1
val["n"] = val.groupby("review").review.transform("size")
pos_inc = val[val.label_abs == 1]
def macro_recall(q):
    return (pos_inc.pos <= np.ceil(q * pos_inc.n - 1e-9)).groupby(pos_inc.review).mean().mean()


q = next(q / 1000 for q in range(1, 1001) if macro_recall(q / 1000) >= 0.95 - 1e-12)
print(f"q = {q:.3f} (keep the top {q:.1%} of every review); val macro recall {macro_recall(q):.4f}")

rows = []
for rid, d in ranked(test).groupby("review", sort=False):
    keep = np.arange(len(d)) < math.ceil(q * len(d) - 1e-9)
    for lev, col in LEVELS.items():
        y = d[col].values == 1
        if not y.any():
            continue
        tp, fp, fn, tn = (keep & y).sum(), (keep & ~y).sum(), (~keep & y).sum(), (~keep & ~y).sum()
        prec, sens = (tp / (tp + fp) if tp + fp else 0.0), tp / (tp + fn)
        rows.append(dict(review_id=rid, level=lev, sens=sens * 100, spec=tn / (tn + fp) * 100, prec=prec * 100,
                         f1=(2 * prec * sens / (prec + sens) * 100) if prec + sens else 0.0,
                         removed=(~keep).mean() * 100, model="BM25"))
bm = pd.DataFrame(rows)

rng = np.random.default_rng(0)
out = []
for lev, g in bm.groupby("level"):
    a = g[METRICS].values
    boot = np.array([a[rng.integers(0, len(a), len(a))].mean(0) for _ in range(10_000)])
    lo, hi = np.percentile(boot, [2.5, 97.5], axis=0)
    for j, m in enumerate(METRICS):
        out.append(dict(model="BM25", level=lev, metric=m, reviews=len(a), mean=a[:, j].mean(), ci_lo=lo[j],
                        ci_hi=hi[j], median=np.median(a[:, j]), q1=np.percentile(a[:, j], 25),
                        q3=np.percentile(a[:, j], 75), min=a[:, j].min(), max=a[:, j].max()))
pd.DataFrame(out).assign(q=q).round(3).to_csv(OUT / "fixed_cutoff_bm25.csv", index=False)

ours = pd.read_csv(OUT / "fixed_threshold_per_review.csv")
per = pd.concat([bm, ours[bm.columns]])
per.round(2).to_csv(OUT / "fixed_cutoff_per_review.csv", index=False)
print(per.groupby(["level", "model"])[METRICS].mean().round(1).to_string())

# --- figure: boxplots over the 31 reviews, abstract level --------------------------------------------------------------
base_rate = 5.6  # macro share of abstract-level includes (fixed_threshold_metrics.py comment in results.tex)
MODELS = [("BM25", "cbm25", "BM25"), ("0.8B", "c08", "0.8B"), ("4B", "c4", "4B"), ("9B", "c9", "9B")]
PANELS = [("sens", "Sensitivity", (0, 100), 95, "95\\% target"),
          ("spec", "Specificity", (0, 100), None, None),
          ("prec", "Precision", (0, 100), base_rate, "random")]
a = per[per.level == "abs"]


def box(v):
    v = np.sort(v)
    q1, med, q3 = np.percentile(v, [25, 50, 75])
    lo_w = v[v >= q1 - 1.5 * (q3 - q1)].min()
    hi_w = v[v <= q3 + 1.5 * (q3 - q1)].max()
    return q1, med, q3, lo_w, hi_w, v.mean()


L = ["% Per-review sensitivity, specificity and precision (abstract level) at a cutoff fixed on the 17 val reviews,",
     "% 31 CLEF TAR 2019 test reviews. Generated by scripts/fixed_cutoff_bm25.py; do not edit by hand.",
     f"% PicoJev: macro threshold (val reviews keep 95% of their includes on average) (0.8B: per-review mean of 3 seeds); BM25: top {q:.1%}"
     " of every review (q fixed on val the same way).",
     "% Boxes: quartiles; whiskers: 1.5 IQR; dots: reviews; diamond: macro mean. Needs pgfplots statistics library.",
     "\\definecolor{c08}{HTML}{1F77B4}\\definecolor{c4}{HTML}{FF7F0E}\\definecolor{c9}{HTML}{2CA02C}",
     "\\definecolor{cbm25}{HTML}{999999}\\definecolor{cgrid}{HTML}{E6E6E6}\\definecolor{ctext}{HTML}{666666}",
     "\\begin{tikzpicture}",
     "\\begin{groupplot}[group style={group size=3 by 1, horizontal sep=0.3cm, y descriptions at=edge left},",
     "  scale only axis, width=0.24\\columnwidth, height=0.45\\columnwidth, ymin=0, ymax=100,",
     "  xmin=0.4, xmax=4.6, xtick={1,2,3,4}, xticklabels={" + ",".join(m[2] for m in MODELS) + "},",
     "  x tick label style={font=\\scriptsize, rotate=90, anchor=east, color=ctext}, ytick={0,20,40,60,80,100},",
     "  ymajorgrids, grid style={cgrid, line width=0.4pt}, axis x line*=bottom, axis y line*=left,",
     "  axis line style={ctext}, tick style={ctext}, yticklabel style={font=\\scriptsize, color=ctext},",
     "  title style={font=\\small, yshift=-3pt}, ylabel={\\%}, label style={font=\\small},",
     "  boxplot/draw direction=y, clip=false]"]
for key, title, _, ref, ref_label in PANELS:
    L.append(f"\\nextgroupplot[title={{{title}}}]")
    if ref is not None:
        L.append(f"\\draw[ctext, dashed, line width=0.5pt] (axis cs:0.4,{ref}) -- (axis cs:4.6,{ref}) "
                 f"node[pos=1, above left, font=\\tiny, inner sep=1pt, color=ctext] {{{ref_label}}};")
    for i, (model, color, _) in enumerate(MODELS, 1):
        v = a[a.model == model][key].values
        assert len(v) == 31, (model, key, len(v))
        q1, med, q3, lw, uw, mean = box(v)
        L.append(f"\\addplot[{color}, line width=0.6pt, fill={color}!20, boxplot prepared={{draw position={i}, "
                 f"lower whisker={lw:.2f}, lower quartile={q1:.2f}, median={med:.2f}, upper quartile={q3:.2f}, "
                 f"upper whisker={uw:.2f}, box extend=0.55}}] coordinates {{}};")
        jit = np.random.default_rng(i).uniform(-0.17, 0.17, len(v))
        pts = " ".join(f"({i + j:.3f},{x:.2f})" for j, x in zip(jit, v))
        L.append(f"\\addplot[only marks, mark=*, mark size=0.5pt, {color}!70!black, opacity=0.6] coordinates {{{pts}}};")
        L.append(f"\\addplot[only marks, mark=diamond*, mark size=1.6pt, black, fill=white] coordinates {{({i},{mean:.2f})}};")
L += ["\\end{groupplot}", "\\end{tikzpicture}"]
(ROOT / "paper/latex/figures/fixed_cutoff_test.tex").write_text("\n".join(L) + "\n")
