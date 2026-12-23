"""All 31 CLEF TAR 2019 Task 2 test reviews (the full test set; 20 Intervention + 8 DTA + 2 qualitative + 1 prognosis):
every system of the paper's main table, macro over reviews, overall and per review type, and Figure 1 (speed vs quality)
as pgfplots code. Nothing is re-scored: per-review values come from the cached score files of entries 27, 40, 41, 42 and
the pyramid run (each test configuration scored once).

Sources (per review):
- fine-tuned and untrained OneJev: results/base/per_review.csv (splits test + test_other; 0.8B = mean of 3 seeds)
- Jev, LGAR: results/jev_release/per_review_all_systems_by_type.csv (also the review types)
- MedCPT bi-encoder, BM25: results/medcpt/per_review.csv (test) + per_review_test_other.csv (fractions -> percent)
- monoT5-3B (query = review title; LGAR's re-ranker scored alone, FINDINGS 28, 42):
  results/lgar/llama-3.3-70b__coreweave-fp16__scale0-19__rq/per_review{,_test_other}.csv (ties by BM25 there; by
  record id the per-review MAP is identical, checked 2026-12-01)
- pyramid designs: results/pyramid/per_review_{test,test_other}.csv, GPU seconds from results/pyramid/summary.csv
Speed of a single model: mean over the 31 reviews of its per-review records/s (= review-weighted mean of the split
means in results/base/speed.json and results/pyramid/speed_*.json). Pyramid: all 82,421 records / its GPU seconds.
Reviews without content-level includes are left out at that level (3 of 31).
GPU time of the fine-tuned models for all 82,421 test records: the measured seconds of the scoring runs
(runs/final/<run>/vllm/speed_reviews.jsonl, summed over the 31 reviews; 0.8B = mean of 3 seeds), priced at the
on-demand rental price of the GPU (paper, Setup "Metrics" and Results "Speed and cost").

  .venv/bin/python scripts/test_all_report.py
  -> results/test_all/{per_review.csv,summary.csv,by_type.csv,paired.csv,markers.csv,gpu_time.csv,report.md},
     paper/figures/pareto_test.tex
"""
import json, sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "release"))
from paired_bootstrap import paired  # noqa: E402
from screener.metrics import holm, randomization_p  # noqa: E402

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
LGAR_RUN = ROOT / "results/lgar/llama-3.3-70b__coreweave-fp16__scale0-19__rq"
t5 = pd.concat([pd.read_csv(LGAR_RUN / f"per_review{sfx}.csv") for sfx in ("", "_test_other")])
t5 = t5[t5.system == "monoT5-3B alone (title)"].assign(system="monoT5-3B")
t5 = t5.melt(id_vars=["system", "review", "level"], value_vars=list(METRICS), var_name="metric")
t5 = t5.rename(columns={"review": "review_id"}).assign(value=lambda d: d.value * 100,
                                                        level=lambda d: d.level.str.replace("abs", "abstract"))
COLS = ["system", "level", "review_id", "metric", "value"]
per = pd.concat([base[COLS], jl[COLS], med[COLS], t5[COLS]])
per["level"] = per.level.replace({"final": "content"})
per = per[per.metric.isin(METRICS)].dropna(subset=["value"])
per["type"] = per.review_id.map(types)
assert per.type.notna().all()
cnt = per.groupby(["system", "level", "metric"]).review_id.nunique()
assert set(cnt.xs("abstract", level=1)) == {31} and set(cnt.xs("content", level=1)) == {28}, cnt
per.to_csv(OUT / "per_review.csv", index=False)

ORDER = ["fine-tuned 0.8B", "fine-tuned 0.8B + review title", "fine-tuned 4B", "fine-tuned 9B", "untrained 0.8B", "untrained 4B", "untrained 9B",
         "Jev (API)", "LGAR (API)", "monoT5-3B", "MedCPT bi-encoder", "BM25"]
summ = per.pivot_table(index="system", columns=["level", "metric"], values="value").loc[ORDER].round(1)
speed = json.loads((ROOT / "results/base/speed.json").read_text())
rps = {s.replace("base ", "untrained "): round(sum(speed[sp][s] * N_REV[sp] for sp in SPLITS) / 31)
       for s in speed["test"]}
summ[("", "rec/s")] = pd.Series(rps)
summ.to_csv(OUT / "summary.csv")

# GPU time and rental cost of the fine-tuned models for the whole test set (2026-12-11, user: cost in the paper).
USD_PER_GPU_HOUR = 2.69   # Runpod Secure Cloud, on-demand, RTX PRO 6000 (fetched 2026-12-03; paper footnote)
FINAL = {"0.8B": [f"0.8B_cochrane_lr0.0001_dta_cont_seed{i}" for i in (1, 2, 3)],   # as scripts/base_report.py
         "4B": ["4B_cochrane_lr0.0001_dta_cont_seed1"], "9B": ["9B_cochrane_lr0.0001_dta_cont_seed1"]}
gpu = []
for size, runs in FINAL.items():
    sp = pd.concat([pd.read_json(ROOT / "runs/final" / r / "vllm/speed_reviews.jsonl", lines=True) for r in runs])
    sp = sp[sp.split.isin(SPLITS)]
    assert (sp.groupby("run").records.sum() == N_REC).all() and (sp.groupby("run").review_id.nunique() == 31).all()
    sec = sp.groupby("run").seconds.sum().mean()
    gpu.append({"system": f"fine-tuned {size}", "runs": len(runs), "seconds": round(sec), "minutes": round(sec / 60, 1),
                "records_per_s_pooled": round(N_REC / sec, 1), "usd": round(sec / 3600 * USD_PER_GPU_HOUR, 2),
                "usd_per_1000_records": round(sec / 3600 * USD_PER_GPU_HOUR / N_REC * 1000, 4)})
gpu = pd.DataFrame(gpu)
gpu.to_csv(OUT / "gpu_time.csv", index=False)

TYPES = ["Intervention", "DTA", "qualitative", "prognosis"]
by_type = per.pivot_table(index="system", columns=["level", "metric", "type"], values="value").loc[ORDER].round(1)
by_type.to_csv(OUT / "by_type.csv")
n_type = per[per.system == "fine-tuned 9B"].groupby(["level", "type"]).review_id.nunique()

TABLE_METRICS = ["MAP", "WSS@95%", "TNR@95%"]


# Two families, each Holm-corrected on its own (fixed before looking at the p-values, 2026-11-30):
# "trained": fine-tuned vs untrained, 3 sizes x 3 metrics x 2 levels = 18 tests (Results, "Effect of fine-tuning");
# "API": every fine-tuned size vs Jev and vs LGAR, 3 x 3 x 2 x 2 = 36 tests (the paper takes only the intervals from
# it; the markers of Table tab:main come from markers.csv below, all five baselines).
# p = the paper's test, the paired randomization test (since 2026-12-14; before: the bootstrap p of paired_bootstrap.paired, so
# the "trained" claim of the paper rested on a second test; every Holm p of that family was .0036, now .0002).
# Added 2026-12-11, a third family of its own, so the two above are unchanged: "size": fine-tuned 4B and 9B vs
# fine-tuned 0.8B, 2 x 3 x 2 = 12 tests. The paper quotes only the interval of 9B - 0.8B (Results, "Speed and cost").
def rand_p(a, b):
    """Randomization p per (level, metric), in the row order of paired(a, b)."""
    return [randomization_p((ga.set_index("review_id").value
                             - b[(b.level == l) & (b.metric == m)].set_index("review_id").value).dropna().values)
            for (l, m), ga in a.groupby(["level", "metric"])]


pairs = []
for size in ("0.8B", "4B", "9B"):
    a, b = (per[per.system == f"{k} {size}"] for k in ("fine-tuned", "untrained"))
    pairs.append(paired(a, b).reset_index().assign(p=rand_p(a, b), comparison=f"fine-tuned - untrained {size}", family="trained"))
for size in ("0.8B", "4B", "9B"):
    for other in ("Jev (API)", "LGAR (API)"):
        a, b = per[per.system == f"fine-tuned {size}"], per[per.system == other]
        pairs.append(paired(a, b).reset_index().assign(p=rand_p(a, b), comparison=f"fine-tuned {size} - {other}", family="API"))
for size in ("4B", "9B"):
    a, b = per[per.system == f"fine-tuned {size}"], per[per.system == "fine-tuned 0.8B"]
    pairs.append(paired(a, b).reset_index().assign(p=rand_p(a, b), comparison=f"fine-tuned {size} - fine-tuned 0.8B", family="size"))
pairs = pd.concat(pairs, ignore_index=True)
pairs = pairs[pairs.metric.isin(TABLE_METRICS)].reset_index(drop=True)
pairs["p Holm"] = pd.concat([holm(g.p) for _, g in pairs.groupby("family")]).round(4)
pairs["p"] = pairs.p.round(5)
assert (pairs.family.value_counts() == pd.Series({"API": 36, "trained": 18, "size": 12})).all()
pairs.to_csv(OUT / "paired.csv", index=False)


# Markers of Table tab:main (2026-11-30, NOTES Decisions; all five baselines since 2026-12-08): every column group (All
# 31 and each review type), each fine-tuned size vs every baseline of the table, paired randomization test over the
# reviews of the group, Holm over the 90 comparisons of each column group (3 sizes x 3 metrics x 2 levels x 5 baselines).
GROUPS = {"All": None, **{t: t for t in TYPES}}
BASELINES = ("Jev (API)", "LGAR (API)", "monoT5-3B", "MedCPT bi-encoder", "BM25")
mk = []
for g, t in GROUPS.items():
    sub = per if t is None else per[per.type == t]
    for size in ("0.8B", "4B", "9B"):
        for other in BASELINES:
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
assert (mk.groupby("group").size() == 90).all()
mk.to_csv(OUT / "markers.csv", index=False)

md = ["# All 31 CLEF TAR 2019 Task 2 test reviews", "", "Written by scripts/test_all_report.py. Macro over reviews; "
      "content level over the 28 reviews with content-level includes.", "", "## Overall", "",
      summ.to_markdown(), "", "## By review type (reviews: "
      + ", ".join(f"{t} {n_type['abstract'][t]}/{n_type['content'][t]}" for t in TYPES) + ", abstract/content)", "",
      by_type.xs("MAP", axis=1, level="metric")[[(l, t) for l in ("abstract", "content") for t in TYPES]].to_markdown(), "", "## Paired (95% bootstrap CI; two-sided paired randomization p, Holm within each family)", "",
      pairs.to_markdown(index=False), "", "## GPU time for all 82,421 test records (measured seconds; US$ at "
      f"{USD_PER_GPU_HOUR} per GPU hour)", "", gpu.to_markdown(index=False), "", "## Table markers (paired randomization test, Holm per column group)", "",
      mk.to_markdown(index=False), ""]

# --- Figure 1: speed vs quality, pgfplots ----------------------------------------------------------------------------
pyr = pd.read_csv(ROOT / "results/pyramid/summary.csv")
ok = set(pyr[(pyr.split == "val") & (pyr["sensitivity abstract"] >= 95)].design)
gpu = pyr[pyr.split.isin(SPLITS) & pyr.design.isin(ok)].groupby("design")["GPU s"].sum()
pp = pd.concat([pd.read_csv(ROOT / f"results/pyramid/per_review_{sp}.csv") for sp in SPLITS])
pp = pp[pp.design.isin(ok)]
assert set(pp.groupby("design").review_id.nunique()) == {31}
# abstract level only since 2026-12-11 (user: content level out of the main text; it is in Table tab:main-content)
# titles without the label level since the figure is one column wide (2026-12-11); the caption names it
# WSS@95% instead of TNR@95% (user 2026-12-11): the established metric of the field and an official CLEF TAR measure
PANELS = [("MAP", "abstract", "MAP"), ("WSS@95%", "abstract", "WSS@95\\%")]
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
# WSS from 25, not 30: BM25 (32.0) right above the x axis read as a second axis line (user 2026-12-11, rendered PDF)
YRANGE = {"MAP": (10, 70), "TNR@95%": (40, 100), "WSS@95%": (25, 85)}
XMIN, XMAX = 25, 400   # data span 30-290 records/s
XREF = 110             # reference labels sit in the gap between the 4B and the 0.8B points
PW, PH, PSEP = 2.7, 3.0, 1.0   # panel width, height, gap between the panels (cm)


# Layout 2026-12-11 (user: the figure wasted space and its axis descriptions did not look scientific): axis labels
# with units instead of panel titles and an "x: ..." line; reference labels inside the panels instead of a margin on
# the right; y range cut to the data (60 points in 3.0cm, the same scale as 70 points in 3.3cm before); legend in one row.
tex = ["% Figure 1: speed vs screening quality on all 31 CLEF TAR 2019 test reviews.",
       "% Generated by scripts/test_all_report.py from cached per-review scores; do not edit by hand.",
       "% Needs \\usepackage{pgfplots}, \\usepgfplotslibrary{groupplots}, \\pgfplotsset{compat=1.17}.",
       "\\definecolor{c08}{HTML}{1F77B4}\\definecolor{c4}{HTML}{FF7F0E}\\definecolor{c9}{HTML}{2CA02C}",
       "\\definecolor{cgrid}{HTML}{E6E6E6}",
       "\\definecolor{ctext}{HTML}{666666}",
       "\\begin{tikzpicture}",
       "% two panels side by side in one column (user 2026-12-11; before: four panels, then two, at full text width).",
       f"% Width budget (column 7.7cm): y label and tick labels 1.0 + panel {PW} + sep {PSEP} + panel {PW} + last x tick label 0.25cm.",
       f"\\begin{{groupplot}}[group style={{group size={len(PANELS)} by 1, horizontal sep={PSEP}cm}},",
       f"  scale only axis, width={PW}cm, height={PH}cm,",
       f"  xmode=log, xmin={XMIN}, xmax={XMAX}, ytick distance=10,",
       "  % x ticks: doublings, evenly spaced on the log axis, all labelled; no minor ticks (30/100/300 with unlabelled\n"
       "  % minor ticks looked irregular in the PDF, user 2026-12-11)\n"
       "  xtick={25,50,100,200,400}, xticklabels={25,50,100,200,400}, minor xtick={},",
       "  ymajorgrids, grid style={cgrid, line width=0.4pt},",
       "  axis x line*=bottom, axis y line*=left, axis line style={ctext}, tick style={ctext},",
       "  % x ticks below the axis; y ticks stay inside, the pgfplots default (user 2026-12-11)\n"
       "  xtick align=outside,",
       "  ticklabel style={font=\\scriptsize, color=ctext}, label style={font=\\footnotesize}, ylabel shift=-2pt,",
       "  clip=false]"]
for i, (m, lvl, title) in enumerate(PANELS):
    col = f"{m} {lvl}"
    refv = {r: summ.loc[r, (lvl, m)] for r in REF}
    unt = {sz: summ.loc[f"untrained {sz}", (lvl, m)] for sz in COLOR}
    lo, hi = YRANGE[m]   # same span (60 points) in every panel, so the panels share one vertical scale
    assert lo <= min(pm[col].min(), min(refv.values()), min(unt.values())) and hi >= pm[col].max(), col
    tex.append(f"\\nextgroupplot[ylabel={{{title} (\\%)}}, ymin={lo}, ymax={hi}]")
    # reference systems: dashed line with the name inside the panel. Lines closer than 1.5 points share one label;
    # a label goes below its line unless the axis or the label of the line below is in the way, then above.
    groups = []
    for r, v in sorted(refv.items(), key=lambda kv: kv[1]):
        tex.append(f"\\draw[ctext, dashed, line width=0.5pt] (axis cs:{XMIN},{v:.2f}) -- (axis cs:{XMAX},{v:.2f});")
        if groups and v - groups[-1][2] < 1.5:
            groups[-1] = (groups[-1][0] + ", " + REFNAME[r], groups[-1][1], v)
        else:
            groups.append((REFNAME[r], v, v))
    used, lh = lo, (hi - lo) * 0.075   # lh: height of a \tiny label in axis units
    for name, v0, v1 in groups:
        below = v0 - lh >= used
        anchor, y, used = ("north", v0, v1) if below else ("south", v1, v1 + lh)
        tex.append(f"\\node[anchor={anchor}, font=\\tiny, ctext, fill=white, inner sep=0.8pt, yshift={'-' if below else ''}1pt] "
                   f"at (axis cs:{XREF},{y:.2f}) {{{name}}};")
    for sz, c in COLOR.items():
        fx, fy = pspeed[sz], summ.loc[f"fine-tuned {sz}", (lvl, m)]
        ux, uy = rps[f"untrained {sz}"], unt[sz]
        # no line from the untrained to the fine-tuned point (user 2026-12-11; before: dotted); colour and x position pair them
        # whisker: 95% bootstrap CI of the macro mean over the reviews (10,000 resamples of the reviews, seed 0, as
        # scripts/ci_run_sets.py); unpaired, so it does not show the paired significance of Table tab:main (user 2026-12-03)
        v = per[(per.system == f"fine-tuned {sz}") & (per.level == lvl) & (per.metric == m)].value.to_numpy()
        clo, chi = np.percentile(np.random.default_rng(0).choice(v, (10000, len(v))).mean(1), [2.5, 97.5])
        assert abs(v.mean() - fy) < 0.06 and lo <= clo and chi <= hi, (sz, col, clo, chi)
        md.append(f"Figure 1 whisker {sz} {col}: {fy:.1f} [{clo:.1f}, {chi:.1f}] (n={len(v)})")
        tex.append(f"\\draw[{c}, line width=0.6pt] (axis cs:{fx:.1f},{clo:.2f}) -- (axis cs:{fx:.1f},{chi:.2f});")
        for yv in (clo, chi):
            tex.append(f"\\draw[{c}, line width=0.6pt] ([xshift=-1.6pt]axis cs:{fx:.1f},{yv:.2f}) -- "
                       f"([xshift=1.6pt]axis cs:{fx:.1f},{yv:.2f});")
        tex.append(f"\\addplot[only marks, mark=o, mark size=1.8pt, {c}, mark options={{fill=white, line width=0.9pt}}] "
                   f"coordinates {{({ux:.1f},{uy:.2f})}};")
        tex.append(f"\\addplot[only marks, mark=*, mark size=2.1pt, {c}, mark options={{draw=white, line width=0.6pt}}] "
                   f"coordinates {{({fx:.1f},{fy:.2f})}};")
        # label beside the point (above it would collide with the whisker); 0.8B on the left, where the panel has room
        side = "south east, xshift=-1.5pt" if sz == "0.8B" else "south west, xshift=1.5pt"
        tex.append(f"\\node[anchor={side}, font=\\scriptsize, inner sep=1pt] at (axis cs:{fx:.1f},{fy:.2f}) {{{sz}}};")
    # no cascade point since 2026-12-02 (user: cascade removed from the paper; one sentence in the Discussion)
tex += ["\\end{groupplot}",
        "% One x label for both panels, and the legend in one row above them. Model sizes are labelled in the panels",
        "% and reference systems at the dashed lines, so the legend only explains marker shapes.",
        f"\\path (group c1r1.south west) -- (group c{len(PANELS)}r1.south east) node[midway, anchor=north, yshift=-0.65cm,",
        "  font=\\footnotesize, inner sep=0pt] {records per second on one GPU (log scale)};",
        f"\\path (group c1r1.north west) -- (group c{len(PANELS)}r1.north east) node[midway, anchor=south, yshift=0.12cm,",
        "  font=\\scriptsize, inner sep=0pt] {\\tikz\\fill[ctext] (0,0) circle (2.1pt);\\hspace{4pt}PicoJev\\hspace{14pt}"
        "\\tikz\\draw[ctext, fill=white, line width=0.9pt] (0,0) circle (1.8pt);\\hspace{4pt}OneJev (base)};",
        "\\end{tikzpicture}", ""]
for d_ in ("paper/figures", "paper/latex/figures"):   # paper/figures = source copy; paper/latex = the paper (submodule)
    (ROOT / d_ / "pareto_test.tex").write_text("\n".join(tex))
(OUT / "report.md").write_text("\n".join(md))
print("\n".join(md))
print({k: round(v) for k, v in pspeed.items()}, "pyramid", CHOSEN, pm.loc[CHOSEN].round(1).to_dict())
