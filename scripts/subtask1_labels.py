"""CLEF TAR 2019 Subtask 1 (No Boolean Search) test labels of the 20 intervention reviews: what they contain, how they
relate to the Subtask 2 labels and to our reference-list matches, and paired tests for the dense-search rankings.

No model run and no re-scoring: label files and the per-review metrics of scripts/dense_lagopoulos_compare.py
(results/dense_search/lagopoulos_per_review.csv, from the frozen score files of FINDINGS 50).

Labels:
- Subtask 1: data/raw/clef_tar_2019_task1_official/ (github.com/CLEF-TAR/tar, commit in SOURCE; positives only)
- Subtask 2: data/raw/intervention.{abs,content}.qrels (the records of the Boolean search, 0/1)
- ours: results/dense_search/unjudged_cochrane.csv (dense candidates outside the Boolean search on the review's
  Cochrane reference lists, FINDINGS 43)

  .venv/bin/python scripts/subtask1_labels.py
Outputs: results/dense_search/subtask1_labels.md, subtask1_labels_per_review.csv, subtask1_tests.csv
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "release"))
from screener.metrics import holm, randomization_p  # noqa: E402

T1 = ROOT / "data/raw/clef_tar_2019_task1_official"
FORK = ROOT / "data/raw/sakrifor_tar_2019task1/2019-TAR/Task1/Testing/Intervention/qrels"
OUT = ROOT / "results" / "dense_search"
DENSE = ROOT / "runs/final/0.8B_cochrane_lr0.0001_dta_cont_seed1/vllm_dense"


def qrels(f):
    return pd.read_csv(f, sep=r"\s+", header=None, names=["topic", "it", "pmid", "rel"], dtype=str)


# 1. the label files
t1 = {n: qrels(T1 / f"task1.test.{n}.intervention.2019.qrels") for n in ("abs", "content")}
t2 = {n: qrels(ROOT / f"data/raw/intervention.{n}.qrels") for n in ("abs", "content")}
same = all((T1 / f"task1.test.{n}.intervention.2019.qrels").read_bytes()
           == (FORK / f"task1.test.{n}.intervention.2019.qrels").read_bytes() for n in ("abs", "content"))
ours = pd.read_csv(OUT / "unjudged_cochrane.csv", dtype=str).query("split == 'test'")

rows = []
for f in sorted(DENSE.glob("dense_test_*_scores.jsonl")):
    d = pd.read_json(f, lines=True)
    rid = d.review_id.iloc[0]
    dense = set(d.record_id.str.removeprefix("pmid:"))
    r = dict(review=rid)
    for n in ("abs", "content"):
        a = set(t1[n][t1[n].topic == rid].pmid)
        b = t2[n][t2[n].topic == rid]
        boolean, inc2 = set(b.pmid), set(b[b.rel == "1"].pmid)
        extra = a - inc2
        r |= {f"t1_{n}": len(a), f"t2_{n}": len(inc2), f"t2_in_t1_{n}": len(inc2 & a), f"extra_{n}": len(extra),
              f"extra_in_boolean_{n}": len(extra & boolean), f"extra_in_dense_{n}": len(extra & dense)}
        o = ours[ours.review == rid]
        o = set(o.pmid) if n == "abs" else set(o[o.group == "included"].pmid)
        r |= {f"ours_{n}": len(o), f"ours_in_extra_{n}": len(o & extra), f"extra_dense_not_ours_{n}": len((extra & dense) - o)}
    rows.append(r)
lab = pd.DataFrame(rows)
lab.to_csv(OUT / "subtask1_labels_per_review.csv", index=False)
tot = lab.drop(columns="review").sum()

# 2. paired tests, PicoJev - MedCPT order, all 20 intervention test reviews, Subtask 1 labels
pr = pd.read_csv(OUT / "lagopoulos_per_review.csv")
pr = pr[pr.labels.isin(["CLEF abs", "CLEF content"])].copy()
pr["system"] = pr.ranking.str.replace(r" s\d$", "", regex=True)
METRICS = ["R@100", "R@1000", "R@5000", "AP"]
m = pr.groupby(["labels", "system", "review"])[METRICS].mean().mul(100)  # 0.8B: mean over the 3 seeds
tests = []
for labels in ("CLEF abs", "CLEF content"):
    for sys_ in ("0.8B", "9B"):
        for metric in METRICS:
            dd = (m.loc[labels, sys_][metric] - m.loc[labels, "MedCPT"][metric]).dropna().values
            means = np.random.default_rng(0).choice(dd, (10_000, len(dd))).mean(1)
            lo, hi = np.percentile(means, [2.5, 97.5])
            tests.append(dict(labels=labels, system=sys_, metric=metric, n=len(dd),
                              medcpt=m.loc[labels, "MedCPT"][metric].mean(), value=m.loc[labels, sys_][metric].mean(),
                              diff=dd.mean(), ci_low=lo, ci_high=hi, better=f"{(dd > 0).sum()}/{len(dd)}",
                              p=randomization_p(dd)))
tests = pd.DataFrame(tests)
tests["p_holm"] = holm(tests.p)
tests.to_csv(OUT / "subtask1_tests.csv", index=False)

L = ["# CLEF TAR 2019 Subtask 1 test labels, 20 intervention reviews", "",
     f"Official files (CLEF-TAR/tar) identical to the copies in the Lagopoulos fork: {same}.", "",
     "Subtask 1 files hold positives only. `extra` = Subtask 1 includes that are not Subtask 2 includes; "
     "`ours` = our reference-list matches among the dense candidates outside the Boolean search "
     "(content level: section Included studies).", "",
     "| | abstract level | content level |", "|---|---|---|"]
for name, key in [("Subtask 1 includes", "t1"), ("Subtask 2 includes (Boolean search)", "t2"),
                  ("Subtask 2 includes that are Subtask 1 includes", "t2_in_t1"), ("extra", "extra"),
                  ("extra inside the Boolean search", "extra_in_boolean"),
                  ("extra among the 50,000 dense candidates", "extra_in_dense"), ("ours", "ours"),
                  ("ours that are extra", "ours_in_extra"),
                  ("extra among the dense candidates, not ours", "extra_dense_not_ours")]:
    L.append(f"| {name} | {tot[key + '_abs']:,} | {tot[key + '_content']:,} |")
L += ["", "## PicoJev order against MedCPT order of the same 50,000 candidates (macro over reviews, %)", "",
      "Difference with 95% bootstrap CI over reviews (10,000 resamples), paired randomization test, Holm over the "
      f"{len(tests)} tests.", "", tests.round(2).to_markdown(index=False)]
(OUT / "subtask1_labels.md").write_text("\n".join(L) + "\n")
print("\n".join(L))
