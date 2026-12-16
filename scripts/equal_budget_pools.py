"""Equal reading budget: the Boolean pool, the dense pool and their union, each ranked by PicoJev (Section 6).

Asked by the AI review of 2026-12-14: Section 6 compares the dense candidates after PicoJev's selection with the whole,
unranked Boolean search, so it does not separate the gain of the wider search from the gain of ranking. Here every pool
is ranked by the same model and the reviewer reads the same number of records from the top of each.

No model run and no re-scoring; post hoc on the frozen score files of the continued-adapter models (0.8B seeds 1-3, 9B):
- Boolean pool: runs/final/<run>/vllm/test_scores.jsonl (the records of the review's Boolean search, Task 2).
- Dense pool: runs/final/<run>/vllm_dense/dense_test_<review>_scores.jsonl (top 50,000 of the dense search).
- Union pool: both, one row per PMID. A record of both pools has a score in both files; the union takes the score of
  the dense file (the two are compared in the report).
Labels: CLEF TAR 2019 Subtask 1 test labels (data/raw/clef_tar_2019_task1_official), all includes of a review whether
or not a pool holds them, so recall has the same denominator in every pool. An unjudged record counts as an exclude.
Ranking by p, ties by PMID. 20 intervention test reviews; 0.8B = mean over the 3 seeds per review, then over reviews.

Budgets: n records read from the top; relative to the size |B| of the review's Boolean search (10, 25, 50, 100, 200%)
and absolute (100, 1,000). A pool with fewer than n records is read to its end.
"Match": the number of records to read until a pool has given as many includes as 95% of the includes of the Boolean
search (ceil), as a share of |B|.
"clean": every record that is a training record of the final models (FINDINGS 80) removed from the pools and the labels.

  .venv/bin/python scripts/equal_budget_pools.py   -> results/equal_budget_pools/
"""
import collections, json, math, os, sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "release"))
from screener.metrics import holm, randomization_p  # noqa: E402

R = ROOT / "runs" / "final"
# DENSE_POOL=title (2026-12-16): dense pool = top 50,000 of MedCPT with the review title (the paper's pipeline since then,
# FINDINGS 87), outputs in results/equal_budget_pools/title/. Default: the HyDE pool (FINDINGS 81).
TITLE = os.environ.get("DENSE_POOL") == "title"
DSUB = "vllm_dense_title" if TITLE else "vllm_dense"
OUT = ROOT / "results" / "equal_budget_pools" / ("title" if TITLE else "")
OUT.mkdir(parents=True, exist_ok=True)
RUNS = {f"0.8B s{s}": f"0.8B_cochrane_lr0.0001_dta_cont_seed{s}" for s in (1, 2, 3)}
RUNS["9B"] = "9B_cochrane_lr0.0001_dta_cont_seed1"
REL = (0.10, 0.25, 0.50, 1.00, 2.00)
ABS = (100, 1000)
POOLS = ("boolean", "dense", "union")
L = ["# Equal reading budget: Boolean, dense and union pools ranked by PicoJev (20 intervention test reviews)", ""]


def say(*lines):
    for line in lines:
        print(line)
        L.append(line)


def qrels(f):
    return pd.read_csv(f, sep=r"\s+", header=None, names=["topic", "it", "pmid", "rel"], dtype=str)


T1 = ROOT / "data/raw/clef_tar_2019_task1_official"
s1 = {n: qrels(T1 / f"task1.test.{n}.intervention.2019.qrels").groupby("topic").pmid.apply(set).to_dict()
      for n in ("abs", "content")}

train = set()  # PMIDs the final models were trained on (either stage, any label)
for stage in ("cochrane", "dta"):
    with open(ROOT / "data/release/rows" / stage / "train.meta.jsonl") as fm:
        for line in fm:
            kind, pmid = json.loads(line)["record_id"].split(":", 1)
            assert kind == "pmid"
            train.add(pmid)


def ranked(df):
    return df.sort_values(["p", "pmid"], ascending=[False, True], kind="stable").pmid.tolist()


rows, agree, sizes = [], [], []
for name, run in RUNS.items():
    b_all = pd.read_json(R / run / "vllm" / "test_scores.jsonl", lines=True, dtype={"record_id": str})
    b_all["pmid"] = b_all.record_id.str.removeprefix("pmid:")
    revs = sorted(p.name.split("_")[2] for p in (R / run / DSUB).glob("dense_test_*_scores.jsonl"))
    assert len(revs) == 20
    for rid in revs:
        b = b_all[b_all.review_id == rid][["pmid", "p"]]
        d = pd.read_json(R / run / DSUB / f"dense_test_{rid}_scores.jsonl", lines=True, dtype={"record_id": str})
        d["pmid"] = d.record_id.str.removeprefix("pmid:")
        assert len(d) == 50_000 and d.pmid.is_unique and b.pmid.is_unique and len(b)
        assert set(d.pmid[d.in_boolean]) == set(d.pmid) & set(b.pmid)
        both = d[["pmid", "p"]].merge(b, on="pmid", suffixes=("_d", "_b"))
        agree.append(dict(run=name, review=rid, both=len(both), max_abs_diff=(both.p_d - both.p_b).abs().max(),
                          mean_abs_diff=(both.p_d - both.p_b).abs().mean(),
                          spearman=both.p_d.rank().corr(both.p_b.rank())))
        u = pd.concat([d[["pmid", "p"]], b[~b.pmid.isin(d.pmid)]])
        assert u.pmid.is_unique and len(u) == len(set(d.pmid) | set(b.pmid))
        pools = {"boolean": b, "dense": d[["pmid", "p"]], "union": u}
        nb = len(b)
        if name == "9B":
            sizes.append(dict(review=rid, boolean=nb, dense=len(d), union=len(u), both=len(both),
                              **{f"inc_{n}": len(s1[n].get(rid, ())) for n in s1},
                              **{f"inc_{n}_{k}": len(s1[n].get(rid, set()) & set(v.pmid)) for n in s1
                                 for k, v in pools.items()}))
        for variant in ("all", "clean"):
            drop = train if variant == "clean" else set()
            for labels in ("abs", "content"):
                rel = s1[labels].get(rid, set()) - drop
                if not rel:
                    continue
                kb = len(rel & set(b.pmid))  # includes of the Boolean search
                need = math.ceil(0.95 * kb)
                for pool, df in pools.items():
                    order = [p for p in ranked(df) if p not in drop]
                    hits = np.cumsum([p in rel for p in order])
                    r = dict(run=name, review=rid, variant=variant, labels=labels, pool=pool, size=len(order),
                             boolean_size=nb, includes=len(rel), in_pool=int(hits[-1]))
                    for f in REL:
                        n = min(round(f * nb), len(order))
                        r[f"found@{int(f * 100)}%"] = int(hits[n - 1]) if n else 0
                    for n in ABS:
                        r[f"found@{n}"] = int(hits[min(n, len(order)) - 1])
                    # records to read until the pool has given `need` includes, as a share of |B| (nan: never)
                    r["match95"] = (np.argmax(hits >= need) + 1) / nb if need and hits[-1] >= need else np.nan
                    rows.append(r)

pr = pd.DataFrame(rows)
pr["system"] = pr.run.str.replace(r" s\d$", "", regex=True)
F = [c for c in pr.columns if c.startswith("found@")]
for c in F:
    pr["R" + c[5:]] = 100 * pr[c] / pr.includes
RC = ["R" + c[5:] for c in F]
pr.to_csv(OUT / "per_review_runs.csv", index=False)
key = ["variant", "labels", "system", "pool", "review"]
m = pr.groupby(key)[F + RC + ["in_pool", "includes", "size", "boolean_size", "match95"]].mean()  # 0.8B: mean of 3 seeds
m["reached"] = pr.groupby(key).match95.apply(lambda x: x.notna().all())
m.reset_index().to_csv(OUT / "per_review.csv", index=False)

sz = pd.DataFrame(sizes)
sz.to_csv(OUT / "pool_sizes.csv", index=False)
say("Pools, totals over the 20 reviews (Subtask 1 includes; an include outside a pool cannot be found in it):", "",
    pd.DataFrame({"records": [sz[k].sum() for k in POOLS],
                  "abstract-level includes": [sz[f"inc_abs_{k}"].sum() for k in POOLS],
                  "content-level includes": [sz[f"inc_content_{k}"].sum() for k in POOLS]}, index=POOLS)
    .to_markdown(), "",
    f"All Subtask 1 includes: {sz.inc_abs.sum():,} abstract level, {sz.inc_content.sum():,} content level. Records in "
    f"both pools: {sz.both.sum():,}. Boolean search per review: median {int(sz.boolean.median()):,}, range "
    f"{sz.boolean.min():,} to {sz.boolean.max():,} records.", "")

ag = pd.DataFrame(agree)
ag.to_csv(OUT / "score_agreement.csv", index=False)
say("Scores of the records in both pools, dense file against Boolean file (per run, over reviews): mean absolute "
    "difference " + ", ".join(f"{k} {v:.4f}" for k, v in ag.groupby("run").mean_abs_diff.mean().items())
    + "; largest " + ", ".join(f"{k} {v:.3f}" for k, v in ag.groupby("run").max_abs_diff.max().items())
    + "; Spearman per review at least " + f"{ag.spearman.min():.4f}.", "")

summ = m.groupby(["variant", "labels", "system", "pool"]).agg(
    **{c: (c, "mean") for c in RC}, **{c + "_total": (c, "sum") for c in F},
    match95_median=("match95", "median"), reached=("reached", "sum"), n=("in_pool", "size"))
summ.reset_index().to_csv(OUT / "summary.csv", index=False)
SHOW = ["R@10%", "R@25%", "R@50%", "R@100%", "R@200%", "R@100", "R@1000"]
for variant, title in (("all", "all records"), ("clean", "without the training records of the final models")):
    for labels in ("abs", "content"):
        t = summ.loc[variant, labels]
        tab = t[SHOW].round(1)
        tab["includes found at 100% (total)"] = t["found@100%_total"].round(1)
        tab["match95: median share of the Boolean workload"] = (100 * t.match95_median).round(1)
        tab["reviews that reach it"] = t.reached.astype(int).astype(str) + f" / {int(t.n.iloc[0])}"
        say(f"Recall of the Subtask 1 includes ({labels}, {title}) after reading n records from the top; n as a share "
            "of the review's Boolean search or absolute. Macro over reviews, %:", "", tab.reset_index().to_markdown(index=False),
            "")

tests = []
for variant in ("all", "clean"):
    for labels in ("abs", "content"):
        for sys_ in ("0.8B", "9B"):
            for a, b_ in (("dense", "boolean"), ("union", "boolean"), ("union", "dense")):
                for c in ("R@25%", "R@50%", "R@100%"):
                    x = m.loc[variant, labels, sys_, a][c]
                    y = m.loc[variant, labels, sys_, b_][c]
                    dd = (x - y).dropna().values
                    lo, hi = np.percentile(np.random.default_rng(0).choice(dd, (10_000, len(dd))).mean(1), [2.5, 97.5])
                    tests.append(dict(variant=variant, labels=labels, system=sys_, comparison=f"{a} - {b_}", budget=c,
                                      n=len(dd), diff=dd.mean(), ci_low=lo, ci_high=hi, better=int((dd > 0).sum()),
                                      worse=int((dd < 0).sum()), p=randomization_p(dd)))
tests = pd.DataFrame(tests)
tests["p_holm"] = tests.groupby(["variant", "labels"]).p.transform(lambda p: holm(p))  # 18 tests per table
tests.to_csv(OUT / "tests.csv", index=False)
for labels in ("abs", "content"):
    t = tests[(tests.variant == "all") & (tests.labels == labels)].drop(columns=["variant", "labels"])
    say(f"Paired differences in recall, {labels}, all records (95% bootstrap CI over reviews, two-sided randomization "
        "test, Holm over the 18 tests of the table):", "", t.round(4).to_markdown(index=False, floatfmt=".3g"), "")
(OUT / "report.md").write_text("\n".join(L) + "\n")
