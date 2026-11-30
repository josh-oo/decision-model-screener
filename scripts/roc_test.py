"""ROC curves and ROC-AUC on all 31 CLEF TAR 2019 Task 2 test reviews (paper appendix), from the cached per-record
scores of the main table (no re-scoring). Systems: fine-tuned 0.8B (mean over seeds 1-3), 4B and 9B (seed 1), Jev,
LGAR, BM25.

- AUC per review = Mann-Whitney statistic, ties counted half (Jev returns two decimals, so it has many ties);
  macro over reviews, as every other metric. Reviews without content-level includes are left out at that level.
- Figure: zoomed to FPR <= 0.5, TPR >= 0.5 (at full scale the LLM curves overlap in the corner).
- Curves: per review the ROC curve (ties as a diagonal segment, consistent with the AUC), TPR read at a fixed FPR
  grid and averaged over reviews (vertical averaging); 0.8B: also averaged over seeds.
- Paired: fine-tuned minus Jev / LGAR per review, 95% bootstrap CI over reviews (metrics.paired); significance by
  the paired randomization test of test_all_report.py, Holm over the comparisons in this file.
- Sanity check: MAP of every system recomputed from the same score frames matches results/test_all/per_review.csv.

Sources: fine-tuned runs/final/<run>/vllm/{test,test_other}_scores.jsonl; Jev results/jev_release/<split>/scores.csv;
LGAR results/lgar/llama-3.3-70b__coreweave-fp16__scale0-19__rq/final_ranking{,_test_other}.csv (LLM score, ties by
monoT5: one rank per record); BM25 (review title as query): test_other from results/medcpt/test_other_scores.csv,
test recomputed with screening.add_bm25 (deterministic, same code).

  .venv/bin/python scripts/roc_test.py
  [--with-4b]
  -> results/roc/{per_review.csv,summary.csv,paired.csv,curves.csv}, paper/{,latex/}figures/roc_test.tex
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "release"))
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))
from screener.metrics import holm, paired, per_review, randomization_p  # noqa: E402

OUT = ROOT / "results/roc"
OUT.mkdir(parents=True, exist_ok=True)
SPLITS = ("test", "test_other")
RUNS = ROOT / "runs/final"
FT = {"fine-tuned 0.8B": [f"0.8B_cochrane_lr0.0001_dta_cont_seed{i}" for i in (1, 2, 3)],
      "fine-tuned 4B": ["4B_cochrane_lr0.0001_dta_cont_seed1"], "fine-tuned 9B": ["9B_cochrane_lr0.0001_dta_cont_seed1"]}
LGAR = ROOT / "results/lgar/llama-3.3-70b__coreweave-fp16__scale0-19__rq"
GRID = np.linspace(0, 1, 501)
LEVELS = {"abstract": "label_abstract", "content": "label_final"}


def std(df):
    """-> review_id, record_id ('pmid:<n>'), p, label_abstract, label_final"""
    return df[["review_id", "record_id", "p", "label_abstract", "label_final"]].assign(
        label_final=lambda d: d.label_final.fillna(0).astype(int), label_abstract=lambda d: d.label_abstract.astype(int))


def from_review_pmid(df, col, labels):
    df = df.merge(labels, on=["review", "pmid"], how="left", validate="1:1")
    assert df.label_abs.notna().all()
    return std(df.rename(columns={"review": "review_id", "label_abs": "label_abstract", "label_content": "label_final"})
               .assign(record_id=lambda d: "pmid:" + d.pmid, p=lambda d: d[col]))


def load():
    """{system: [score frame per seed]} over both splits."""
    sysd = {}
    for name, runs in FT.items():
        sysd[name] = [std(pd.concat(pd.read_json(RUNS / r / "vllm" / f"{s}_scores.jsonl", lines=True) for s in SPLITS))
                      for r in runs]
    sysd["Jev (API)"] = [std(pd.concat(pd.read_csv(ROOT / f"results/jev_release/{s}/scores.csv") for s in SPLITS))]
    labels = pd.concat(pd.read_csv(ROOT / f"results/medcpt/{s}_scores.csv", dtype={"pmid": str})
                       for s in SPLITS)[["review", "pmid", "label_abs", "label_content"]]
    lg = pd.concat(pd.read_csv(LGAR / f"final_ranking{'' if s == 'test' else '_' + s}.csv", dtype={"pmid": str})
                   for s in SPLITS)
    sysd["LGAR (API)"] = [from_review_pmid(lg, "lgar", labels)]
    import screening as S   # BM25 for the 20 intervention reviews (test_other has it cached)
    rec, crit = S.load_records()
    rec = S.add_bm25(rec, crit)[["review", "pmid", "bm25"]].assign(pmid=lambda d: d.pmid.astype(str))
    oth = pd.read_csv(ROOT / "results/medcpt/test_other_scores.csv", dtype={"pmid": str})[["review", "pmid", "bm25"]]
    sysd["BM25"] = [from_review_pmid(pd.concat([rec, oth]), "bm25", labels)]
    for name, frames in sysd.items():
        for f in frames:
            assert len(f) == 82_421 and f.review_id.nunique() == 31, (name, len(f))
    return sysd


def auc(p, y):
    """Mann-Whitney AUC, ties half."""
    r = pd.Series(p).rank(method="average").values
    pos = y == 1
    n1, n0 = pos.sum(), (~pos).sum()
    return (r[pos].sum() - n1 * (n1 + 1) / 2) / (n1 * n0)


def curve(p, y):
    """TPR at GRID (FPR) of the ROC curve; tied scores form one diagonal segment."""
    d = pd.DataFrame({"p": p, "y": y}).groupby("p", sort=True).y.agg(["sum", "count"]).iloc[::-1]
    tp = np.concatenate([[0], d["sum"].cumsum().values]) / y.sum()
    fp = np.concatenate([[0], (d["count"] - d["sum"]).cumsum().values]) / (len(y) - y.sum())
    keep = np.r_[fp[1:] != fp[:-1], True]   # per FPR value the highest TPR (end of a vertical step)
    return np.interp(GRID, fp[keep], tp[keep])


sysd = load()
per, curves = [], []
for name, frames in sysd.items():
    for level, col in LEVELS.items():
        for rid in sorted(frames[0].review_id.unique()):
            vals, cur = [], []
            for f in frames:
                g = f[f.review_id == rid]
                y, p = g[col].values, g.p.values
                if y.sum() == 0:
                    break
                vals.append(auc(p, y))
                cur.append(curve(p, y))
            if vals:
                per.append({"system": name, "level": level, "review_id": rid, "metric": "AUC",
                            "value": 100 * np.mean(vals)})
                curves.append(pd.DataFrame({"system": name, "level": level, "review_id": rid, "fpr": GRID,
                                            "tpr": np.mean(cur, 0)}))
per = pd.DataFrame(per)
assert (per.groupby(["system", "level"]).review_id.nunique().unstack()[["abstract", "content"]] == [31, 28]).all().all()

# sanity: MAP from these frames = the main table's per-review MAP
ref = pd.read_csv(ROOT / "results/test_all/per_review.csv").query("metric == 'MAP'")
for name, frames in sysd.items():
    m = pd.concat(per_review(f) for f in frames).query("metric == 'MAP'").replace({"level": {"final": "content"}})
    m = m.groupby(["level", "review_id"]).value.mean()
    r = ref[ref.system == name].set_index(["level", "review_id"]).value
    assert len(r) == 59 and (m.reindex(r.index) - r).abs().max() < 0.05, (name, (m.reindex(r.index) - r).abs().max())
per.to_csv(OUT / "per_review.csv", index=False)

ORDER = list(sysd)
summ = per.pivot_table(index="system", columns="level", values="value").loc[ORDER].round(1)
summ.to_csv(OUT / "summary.csv")
cv = pd.concat(curves).groupby(["system", "level", "fpr"], as_index=False).tpr.mean()
cv.to_csv(OUT / "curves.csv", index=False)

rows = []
for size in ("0.8B", "4B", "9B"):
    for other in ("Jev (API)", "LGAR (API)"):
        a = per[per.system == f"fine-tuned {size}"]
        pr = paired(a, per[per.system == other]).reset_index().assign(comparison=f"fine-tuned {size} - {other}")
        for i, r in pr.iterrows():
            ga = a[a.level == r.level].set_index("review_id").value
            gb = per[(per.system == other) & (per.level == r.level)].set_index("review_id").value
            pr.loc[i, "p rand"] = randomization_p((ga - gb).dropna().values)
        rows.append(pr)
pairs = pd.concat(rows, ignore_index=True).drop(columns="p")
pairs["p Holm"] = holm(pairs["p rand"]).round(4)
pairs.to_csv(OUT / "paired.csv", index=False)
print(summ.to_string(), "\n")
print(pairs.to_string(index=False))

# --- figure: pgfplots, 2x2 (columns abstract / content; top full ROC with chance line, bottom zoom) ---------------------
# Jev and LGAR get their own hues (violet, red: categorical slots 7 and 8 of the palette used in Figure 1) so their
# curves can be told apart; BM25 stays gray. The full-range row shows the chance diagonal, which the zoom cannot.
STYLE = {"fine-tuned 0.8B": ("c08", "solid", "line width=1.1pt", "0.8B"),
         "fine-tuned 4B": ("c4", "solid", "line width=1.1pt", "4B"),
         "fine-tuned 9B": ("c9", "solid", "line width=1.1pt", "9B"),
         "Jev (API)": ("cjev", "dashed", "line width=0.9pt", "Jev"),
         "LGAR (API)": ("clgar", "dash dot", "line width=0.9pt", "LGAR"),
         "BM25": ("ctext", "dotted", "line width=1.0pt", "BM25")}
SHOW = [s for s in STYLE if s != "fine-tuned 4B" or "--with-4b" in sys.argv]   # 4B only on request (close to 9B)
tex = ["% ROC curves on all 31 CLEF TAR 2019 test reviews (vertical average over reviews; 0.8B also over seeds).",
       "% Generated by scripts/roc_test.py from cached per-record scores; do not edit by hand.",
       "% Needs pgfplots + groupplots; fine-tuned colors as in Figure 1 (pareto_test.tex).",
       "\\definecolor{c08}{HTML}{257DE0}\\definecolor{c4}{HTML}{F47230}\\definecolor{c9}{HTML}{00B894}",
       "\\definecolor{cjev}{HTML}{6A4CE2}\\definecolor{clgar}{HTML}{EC4647}",
       "\\definecolor{cgrid}{HTML}{E6E6E6}\\definecolor{ctext}{HTML}{666666}",
       "\\begin{tikzpicture}",
       "\\begin{groupplot}[group style={group size=2 by 2, horizontal sep=1.2cm, vertical sep=1.4cm},",
       "  width=0.40\\textwidth, height=0.36\\textwidth, grid=major, grid style={cgrid, line width=0.4pt},",
       "  axis x line*=bottom, axis y line*=left, axis line style={ctext}, tick style={ctext},",
       "  ticklabel style={font=\\tiny, color=ctext}, title style={font=\\scriptsize, at={(0,1)}, anchor=south west},",
       "  xlabel={false positive rate}, ylabel={true positive rate}, label style={font=\\scriptsize},",
       "  every axis plot/.append style={no marks}, clip=true]"]
for row in ("full", "zoom"):
    for i, level in enumerate(LEVELS):
        if row == "full":
            opts = ("xmin=0, xmax=1, ymin=0, ymax=1, xtick={0,0.2,0.4,0.6,0.8,1}, ytick={0,0.2,0.4,0.6,0.8,1}, "
                    f"title={{{level.capitalize()} level}}")
        else:
            opts = ("xmin=0, xmax=0.5, ymin=0.5, ymax=1, xtick={0,0.1,0.2,0.3,0.4,0.5}, "
                    f"ytick={{0.5,0.6,0.7,0.8,0.9,1}}, title={{{level.capitalize()} level, zoomed}}")
        tex.append(f"\\nextgroupplot[{opts}" + (", ylabel={}" if i else "") + "]")
        if row == "full":
            tex.append("\\draw[ctext, line width=0.5pt] (axis cs:0,0) -- (axis cs:1,1) "
                       "node[pos=0.72, below right, font=\\tiny, inner sep=1pt] {chance};")
            tex.append("\\draw[ctext, line width=0.4pt, densely dotted] (axis cs:0,0.5) rectangle (axis cs:0.5,1);")
        else:
            tex.append("\\draw[ctext, line width=0.4pt, densely dotted] (axis cs:0,0.95) -- (axis cs:0.5,0.95);")
        for s in SHOW:
            c, dash, lw, _ = STYLE[s]
            g = cv[(cv.system == s) & (cv.level == level)]
            if row == "full":
                g = g[(np.arange(len(g)) % 4 == 0) | (g.fpr <= 0.05) | (g.fpr == g.fpr.max())]
            else:
                g = g[(g.fpr <= 0.5) & ((np.arange(len(g)) % 2 == 0) | (g.fpr <= 0.05))]   # steep start kept
                g = g[g.tpr >= 0.45]   # below the axis: drawn only from just under its lower edge (clipped)
            pts = " ".join(f"({x:.3f},{y:.4f})" for x, y in zip(g.fpr, g.tpr))
            tex.append(f"\\addplot[{c}, {dash}, {lw}] coordinates {{{pts}}};")
tex += ["\\end{groupplot}",
        "\\path (group c1r2.south west) -- (group c2r2.south east) node[midway, anchor=north, yshift=-0.75cm,",
        "  font=\\tiny, inner sep=0pt] {" + " \\quad ".join(
            f"\\tikz\\draw[{STYLE[s][0]}, {STYLE[s][1]}, {STYLE[s][2]}] (0,0) -- (0.45,0); "
            f"{STYLE[s][3]} ({summ.loc[s, 'abstract']:.1f} / {summ.loc[s, 'content']:.1f})" for s in SHOW) + "};",
        "\\end{tikzpicture}", ""]
for d in ("paper/figures", "paper/latex/figures"):   # paper/figures = source copy, as pareto_test.tex
    (ROOT / d / "roc_test.tex").write_text("\n".join(tex))
