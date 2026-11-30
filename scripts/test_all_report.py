"""All 31 CLEF TAR 2019 Task 2 test reviews (the full test set; 20 Intervention + 8 DTA + 2 qualitative + 1 prognosis):
every system of the paper's main table, macro over reviews, overall and per review type, and Figure 1 (speed vs quality)
as pgfplots code. Nothing is re-scored: per-review values come from the cached score files of entries 27, 40, 41, 42 and
the pyramid run (each test configuration scored once).

Sources (per review):
- fine-tuned and untrained OneJev: results/base/per_review.csv (splits test + test_other; 0.8B = mean of 3 seeds)
- Jev, LGAR: results/jev_release/per_review_all_systems_by_type.csv (also the review types)
- MedCPT bi-encoder, BM25: results/medcpt/per_review.csv (test) + per_review_test_other.csv (fractions -> percent)
- pyramid designs: results/pyramid/per_review_{test,test_other}.csv, GPU seconds from results/pyramid/summary.csv
Speed of a single model: mean over the 31 reviews of its per-review records/s (= review-weighted mean of the split
means in results/base/speed.json and results/pyramid/speed_*.json). Pyramid: all 82,421 records / its GPU seconds.
Reviews without content-level includes are left out at that level (3 of 31).

  .venv/bin/python scripts/test_all_report.py
  -> results/test_all/{per_review.csv,summary.csv,by_type.csv,paired.csv,markers.csv,report.md}, paper/figures/pareto_test.tex
"""
import json, sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "release"))
from screener.metrics import paired  # noqa: E402

OUT = ROOT / "results/test_all"
OUT.mkdir(parents=True, exist_ok=True)
SPLITS = ("test", "test_other")
N_REV = {"test": 20, "test_other": 11}
N_REC = 41_996 + 40_425
METRICS = ("MAP", "TNR@95%", "WSS@95%", "R@10%")

# --- per-review values of every system -------------------------------------------------------------------------------
base = pd.read_csv(ROOT / "results/base/per_review.csv")
base = base[base.split.isin(SPLITS)]
base["system"] = base.system.str.replace("base ", "untrained ")
jl = pd.read_csv(ROOT / "results/jev_release/per_review_all_systems_by_type.csv")
types = jl.drop_duplicates("review_id").set_index("review_id")["type"]
jl = jl[jl.system.isin(["Jev", "LGAR"])].assign(system=lambda d: d.system + " (API)")
med = pd.concat([pd.read_csv(ROOT / "results/medcpt/per_review.csv").query("split == 'test'"),
                 pd.read_csv(ROOT / "results/medcpt/per_review_test_other.csv")])
med = med[med.system.isin(["MedCPT bi-encoder (title)", "BM25 (title)"])]
med = med.melt(id_vars=["split", "system", "review", "level"], value_vars=list(METRICS), var_name="metric")
med = med.rename(columns={"review": "review_id"}).assign(value=lambda d: d.value * 100,
                                                          level=lambda d: d.level.str.replace("abs", "abstract"))
med["system"] = med.system.map({"MedCPT bi-encoder (title)": "MedCPT bi-encoder", "BM25 (title)": "BM25"})
COLS = ["system", "level", "review_id", "metric", "value"]
per = pd.concat([base[COLS], jl[COLS], med[COLS]])
per["level"] = per.level.replace({"final": "content"})
per = per[per.metric.isin(METRICS)].dropna(subset=["value"])
per["type"] = per.review_id.map(types)
assert per.type.notna().all()
cnt = per.groupby(["system", "level", "metric"]).review_id.nunique()
assert set(cnt.xs("abstract", level=1)) == {31} and set(cnt.xs("content", level=1)) == {28}, cnt
per.to_csv(OUT / "per_review.csv", index=False)

ORDER = ["fine-tuned 0.8B", "fine-tuned 4B", "fine-tuned 9B", "untrained 0.8B", "untrained 4B", "untrained 9B",
         "Jev (API)", "LGAR (API)", "MedCPT bi-encoder", "BM25"]
summ = per.pivot_table(index="system", columns=["level", "metric"], values="value").loc[ORDER].round(1)
speed = json.loads((ROOT / "results/base/speed.json").read_text())
rps = {s.replace("base ", "untrained "): round(sum(speed[sp][s] * N_REV[sp] for sp in SPLITS) / 31)
       for s in speed["test"]}
summ[("", "rec/s")] = pd.Series(rps)
summ.to_csv(OUT / "summary.csv")

TYPES = ["Intervention", "DTA", "qualitative", "prognosis"]
by_type = per.pivot_table(index="system", columns=["level", "metric", "type"], values="value").loc[ORDER].round(1)
by_type.to_csv(OUT / "by_type.csv")
n_type = per[per.system == "fine-tuned 9B"].groupby(["level", "type"]).review_id.nunique()

TABLE_METRICS = ["MAP", "WSS@95%", "TNR@95%"]


def holm(pv):
    """Holm-adjusted p-values (step-down, monotone, capped at 1)."""
    order = pv.sort_values().index
    adj, run = {}, 0.0
    for i, k in enumerate(order):
        run = max(run, min(1.0, (len(pv) - i) * pv[k]))
        adj[k] = run
    return pd.Series(adj)[pv.index]


# Two families, each Holm-corrected on its own (fixed before looking at the p-values, 2026-11-30):
# "trained": fine-tuned vs untrained, 3 sizes x 3 metrics x 2 levels = 18 tests;
# "API": every fine-tuned size vs Jev and vs LGAR, 3 x 3 x 2 x 2 = 36 tests (the markers in Table tab:main).
pairs = []
for size in ("0.8B", "4B", "9B"):
    a, b = (per[per.system == f"{k} {size}"] for k in ("fine-tuned", "untrained"))
    pairs.append(paired(a, b).reset_index().assign(comparison=f"fine-tuned - untrained {size}", family="trained"))
for size in ("0.8B", "4B", "9B"):
    for other in ("Jev (API)", "LGAR (API)"):
        a, b = per[per.system == f"fine-tuned {size}"], per[per.system == other]
        pairs.append(paired(a, b).reset_index().assign(comparison=f"fine-tuned {size} - {other}", family="API"))
pairs = pd.concat(pairs, ignore_index=True)
pairs = pairs[pairs.metric.isin(TABLE_METRICS)].reset_index(drop=True)
pairs["p Holm"] = pd.concat([holm(g.p) for _, g in pairs.groupby("family")]).round(4)
assert (pairs.family.value_counts() == pd.Series({"API": 36, "trained": 18})).all()
pairs.to_csv(OUT / "paired.csv", index=False)


def randomization_p(d, draws=100_000):
    """Two-sided paired randomization test: share of sign flips of the per-review differences whose mean is at least
    as far from 0 as the observed mean. Exact (all 2^n flips) for n <= 16, else Monte Carlo with the observed flip
    counted. Valid for any n: with 1 or 2 reviews it cannot fall below 1 or 0.5."""
    d = np.asarray(d, float)
    n, obs = len(d), abs(d.mean()) - 1e-9
    if n <= 16:
        signs = 1 - 2 * ((np.arange(2 ** n)[:, None] >> np.arange(n)) & 1)
        return float((np.abs((signs * d).mean(1)) >= obs).mean())
    signs = np.random.default_rng(0).choice([-1, 1], (draws, n))
    return float(((np.abs((signs * d).mean(1)) >= obs).sum() + 1) / (draws + 1))


# Markers of Table tab:main (2026-11-30, NOTES Decisions): every column group (All 31 and each review type), each
# fine-tuned size vs Jev and vs LGAR, paired randomization test over the reviews of the group, Holm over the 36
# comparisons of each column group (3 sizes x 3 metrics x 2 levels x 2 baselines).
GROUPS = {"All": None, **{t: t for t in TYPES}}
mk = []
for g, t in GROUPS.items():
    sub = per if t is None else per[per.type == t]
    for size in ("0.8B", "4B", "9B"):
        for other in ("Jev (API)", "LGAR (API)"):
            for (lvl, m), ga in sub[sub.system == f"fine-tuned {size}"].groupby(["level", "metric"]):
                if m not in TABLE_METRICS:
                    continue
                gb = sub[(sub.system == other) & (sub.level == lvl) & (sub.metric == m)].set_index("review_id").value
                d = (ga.set_index("review_id").value - gb).dropna()
                mk.append({"group": g, "level": lvl, "metric": m, "system": f"fine-tuned {size}", "vs": other,
                           "n": len(d), "A-B": round(d.mean(), 1), "A>B": f"{(d > 0).sum()}/{len(d)}",
                           "p": randomization_p(d.values)})
mk = pd.DataFrame(mk)
mk["p Holm"] = pd.concat([holm(x.p) for _, x in mk.groupby("group")])
mk[["p", "p Holm"]] = mk[["p", "p Holm"]].round(4)
assert (mk.groupby("group").size() == 36).all()
mk.to_csv(OUT / "markers.csv", index=False)

md = ["# All 31 CLEF TAR 2019 Task 2 test reviews", "", "Written by scripts/test_all_report.py. Macro over reviews; "
      "content level over the 28 reviews with content-level includes.", "", "## Overall", "",
      summ.to_markdown(), "", "## By review type (reviews: "
      + ", ".join(f"{t} {n_type['abstract'][t]}/{n_type['content'][t]}" for t in TYPES) + ", abstract/content)", "",
      by_type.xs("MAP", axis=1, level="metric")[[(l, t) for l in ("abstract", "content") for t in TYPES]].to_markdown(), "", "## Paired (95% bootstrap CI; two-sided bootstrap p, Holm within each family)", "",
      pairs.to_markdown(index=False), "", "## Table markers (paired randomization test, Holm per column group)", "",
      mk.to_markdown(index=False), ""]

# --- Figure 1: speed vs quality, pgfplots ----------------------------------------------------------------------------
pyr = pd.read_csv(ROOT / "results/pyramid/summary.csv")
ok = set(pyr[(pyr.split == "val") & (pyr["sensitivity abstract"] >= 95)].design)
gpu = pyr[pyr.split.isin(SPLITS) & pyr.design.isin(ok)].groupby("design")["GPU s"].sum()
pp = pd.concat([pd.read_csv(ROOT / f"results/pyramid/per_review_{sp}.csv") for sp in SPLITS])
pp = pp[pp.design.isin(ok)]
assert set(pp.groupby("design").review_id.nunique()) == {31}
PANELS = [("MAP", "abstract", "MAP, abstract level"), ("MAP", "content", "MAP, content level"),
          ("TNR@95%", "abstract", "TNR@95\\%, abstract level"), ("TNR@95%", "content", "TNR@95\\%, content level")]
pm = {}
for m, lvl, _ in PANELS:
    col = f"{m} {lvl}"
    if lvl == "content":   # same rule as the single systems: reviews without content-level includes are left out
        keep = per[(per.level == "content") & (per.system == "fine-tuned 9B")].review_id.unique()
        pm[col] = pp[pp.review_id.isin(keep)].groupby("design")[col].mean()
    else:
        pm[col] = pp.groupby("design")[col].mean()
pm = pd.DataFrame(pm).assign(rps=N_REC / gpu)
# check: the pyramid's single-model designs reproduce the per-review values of the main table
for size in ("0.8B", "4B", "9B"):
    assert abs(pm.loc[size, "MAP abstract"] - summ.loc[f"fine-tuned {size}", ("abstract", "MAP")]) < 0.06, size
pspeed = {sz: sum(json.loads((ROOT / f"results/pyramid/speed_{sp}.json").read_text())[sz] * N_REV[sp]
                  for sp in SPLITS) / 31 for sz in ("0.8B", "4B", "9B")}
CHOSEN = "0.8B@P>=0.0003 -> 9B"   # chosen on val by scripts/pyramid.py (was 4B@0.98 -> 9B with the merge + new adapter models)
CASCADE_TEX = " $\\rightarrow$ ".join(st.split("@")[0] for st in CHOSEN.split(" -> ")).replace(" ", "")   # 0.8B$\rightarrow$9B
REF = ["Jev (API)", "LGAR (API)", "MedCPT bi-encoder", "BM25"]
REFNAME = {"Jev (API)": "Jev", "LGAR (API)": "LGAR", "MedCPT bi-encoder": "MedCPT", "BM25": "BM25"}
COLOR = {"0.8B": "c08", "4B": "c4", "9B": "c9"}
YRANGE = {"MAP": (0, 70), "TNR@95%": (30, 100)}


tex = ["% Figure 1: speed vs screening quality on all 31 CLEF TAR 2019 test reviews.",
       "% Generated by scripts/test_all_report.py from cached per-review scores; do not edit by hand.",
       "% Needs \\usepackage{pgfplots}, \\usepgfplotslibrary{groupplots}, \\pgfplotsset{compat=1.17}.",
       "\\definecolor{c08}{HTML}{257DE0}\\definecolor{c4}{HTML}{F47230}\\definecolor{c9}{HTML}{00B894}",
       "\\definecolor{cpyr}{HTML}{F2A600}\\definecolor{cgrid}{HTML}{E6E6E6}",
       "\\definecolor{ctext}{HTML}{666666}",
       "\\begin{tikzpicture}",
       "\\begin{groupplot}[group style={group size=2 by 2, horizontal sep=1.5cm, vertical sep=1.1cm,",
       "    xlabels at=edge bottom, xticklabels at=edge bottom},",
       "  width=0.40\\textwidth, height=4.6cm, xmode=log, xmin=18, xmax=500, ytick distance=10,",
       "  xtick={25,50,100,200,400}, xticklabels={25,50,100,200,400},",
       "  minor xtick={}, grid=major, grid style={cgrid, line width=0.4pt},",
       "  axis x line*=bottom, axis y line*=left, axis line style={ctext}, tick style={ctext},",
       "  ticklabel style={font=\\scriptsize, color=ctext}, title style={font=\\small, at={(0,1)}, anchor=south west},",
       "  xlabel={records per second, one GPU (log scale)}, xlabel style={font=\\scriptsize},",
       "  clip=false]"]
for i, (m, lvl, title) in enumerate(PANELS):
    col = f"{m} {lvl}"
    refv = {r: summ.loc[r, (lvl, m)] for r in REF}
    unt = {sz: summ.loc[f"untrained {sz}", (lvl, m)] for sz in COLOR}
    lo, hi = YRANGE[m]   # same span (70 points) in every panel, so the panels share one vertical scale
    assert lo <= min(pm[col].min(), min(refv.values()), min(unt.values())) and hi >= pm[col].max(), col
    tex.append(f"\\nextgroupplot[title={{{title}}}, ymin={lo}, ymax={hi}]")
    last, gap = None, (hi - lo) * 0.06
    for r, v in sorted(refv.items(), key=lambda kv: kv[1]):
        y = v if last is None else max(v, last + gap)
        last = y
        tex.append(f"\\draw[ctext, dashed, line width=0.5pt] (axis cs:18,{v:.2f}) -- (axis cs:500,{v:.2f});")
        tex.append(f"\\node[anchor=west, font=\\tiny, ctext, inner sep=1pt] at (axis cs:520,{y:.2f}) {{{REFNAME[r]}}};")
    for sz, c in COLOR.items():
        fx, fy = pspeed[sz], summ.loc[f"fine-tuned {sz}", (lvl, m)]
        ux, uy = rps[f"untrained {sz}"], unt[sz]
        tex.append(f"\\draw[{c}, opacity=0.6, line width=0.6pt] (axis cs:{ux:.1f},{uy:.2f}) -- (axis cs:{fx:.1f},{fy:.2f});")
        tex.append(f"\\addplot[only marks, mark=o, mark size=1.8pt, {c}, mark options={{fill=white, line width=0.9pt}}] "
                   f"coordinates {{({ux:.1f},{uy:.2f})}};")
        tex.append(f"\\addplot[only marks, mark=*, mark size=2.1pt, {c}, mark options={{draw=white, line width=0.6pt}}] "
                   f"coordinates {{({fx:.1f},{fy:.2f})}};")
        tex.append(f"\\node[above, font=\\scriptsize, inner sep=1pt, yshift=2pt] at (axis cs:{fx:.1f},{fy:.2f}) {{{sz}}};")
    r = pm.loc[CHOSEN]
    tex.append(f"\\addplot[only marks, mark=diamond*, mark size=2.4pt, cpyr, mark options={{draw=white, line width=0.5pt}}] "
               f"coordinates {{({r.rps:.1f},{r[col]:.2f})}};")
    tex.append(f"\\node[below, font=\\tiny, inner sep=1pt, yshift=-3pt] at (axis cs:{r.rps:.1f},{r[col]:.2f}) "
               f"{{{CASCADE_TEX}}};")
tex += ["\\end{groupplot}",
        "% legend: a plain node below the two lower panels (no extra TikZ libraries needed)",
        "\\path (group c1r2.south west) -- (group c2r2.south east) node[midway, anchor=north, yshift=-1.0cm,",
        "  font=\\scriptsize, inner sep=0pt] {\\begin{tabular}{@{}l@{\\hspace{4pt}}l@{\\hspace{14pt}}l@{\\hspace{4pt}}l@{}}",
        "  \\tikz\\fill[c08] (0,0) circle (2pt); & fine-tuned 0.8B &",
        "  \\tikz\\draw[ctext, fill=white, line width=0.9pt] (0,0) circle (1.8pt); & untrained, "
        "joined to the fine-tuned model \\\\",
        "  \\tikz\\fill[c4] (0,0) circle (2pt); & fine-tuned 4B &",
        "  \\tikz\\fill[cpyr] (0,0) -- (2.4pt,2.4pt) -- (4.8pt,0) -- (2.4pt,-2.4pt) -- cycle; & "
        f"cascade {CASCADE_TEX}, chosen on validation reviews \\\\",
        "  \\tikz\\fill[c9] (0,0) circle (2pt); & fine-tuned 9B &",
        "  \\tikz\\draw[ctext, dashed] (0,0) -- (0.5,0); & reference systems (API or no GPU; same records)",
        "  \\end{tabular}};",
        "\\end{tikzpicture}", ""]
(ROOT / "paper/figures/pareto_test.tex").write_text("\n".join(tex))
(OUT / "report.md").write_text("\n".join(md))
print("\n".join(md))
print({k: round(v) for k, v in pspeed.items()}, "pyramid", CHOSEN, pm.loc[CHOSEN].round(1).to_dict())
