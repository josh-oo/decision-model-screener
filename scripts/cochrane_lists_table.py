"""Appendix table: unjudged dense candidates (20 intervention test reviews, top 50k, outside the Boolean set) on the
Cochrane reference lists of their review, by list, and how many of them the continued-adapter models select at
their val-fitted dense threshold (thresholds from results/dense_search/cont_per_review.csv, scripts/dense_cont_report.py).

  .venv/bin/python scripts/cochrane_lists_table.py

Output: results/dense_search/cochrane_lists.csv (printed as well).
"""
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
R = ROOT / "runs" / "final"
OUT = ROOT / "results" / "dense_search"
RUN8 = "0.8B_cochrane_lr0.0001_dta_cont_seed{}"
RUN9 = "9B_cochrane_lr0.0001_dta_cont_seed1"
GROUPS = [("included", "Included studies"), ("excluded", "Excluded studies"),
          ("awaitingAssessmentStudies", "Awaiting assessment"), ("ongoingStudies", "Ongoing studies")]

u = pd.read_csv(OUT / "unjudged_cochrane.csv", dtype={"pmid": str})
u = u[u.split == "test"].copy()
u["record_id"] = "pmid:" + u.pmid
thr = pd.read_csv(OUT / "cont_per_review.csv")

kept = {}
for model, seed, run in [("0.8B", s, RUN8.format(s)) for s in (1, 2, 3)] + [("9B", 1, RUN9)]:
    t = thr[(thr.model == model) & (thr.seed == seed)].set_index("review").t_dense
    sel = set()
    for rid in u.review.unique():
        d = pd.read_json(R / run / "vllm_dense" / f"dense_test_{rid}_scores.jsonl", lines=True)
        sel |= {(rid, x) for x in d[d.p >= t[rid]].record_id}
    kept[model, seed] = sel

rows = []
for g, name in GROUPS:
    x = u[u.group == g]
    keys = set(zip(x.review, x.record_id))
    rows.append(dict(section=name, records=len(x), studies=len(set(zip(x.review, x.study))),
                     reviews=x.review.nunique(),
                     sel_08b=sum(len(keys & kept["0.8B", s]) for s in (1, 2, 3)) / 3,
                     sel_9b=len(keys & kept["9B", 1])))
df = pd.DataFrame(rows)
tot = df[["records", "studies", "sel_08b", "sel_9b"]].sum()
df.loc[len(df)] = dict(section="Total", reviews=u.review.nunique(), **tot)
df.to_csv(OUT / "cochrane_lists.csv", index=False)
print(df.to_string(index=False))
