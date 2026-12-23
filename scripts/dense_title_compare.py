"""PicoJev on the dense search without HyDE (FINDINGS 85; user 2026-12-16): the first 50,000 records of MedCPT with the
review title as query (Query Encoder; FINDINGS 84) against the first 50,000 of the paper's dense search (hypothetical
study through the Article Encoder), both ranked by the same frozen models. 20 intervention test reviews, CLEF TAR 2019
Subtask 1 labels (positives only; every include counts in the denominator). Only the query of the dense search differs
(text and encoder).

Score files: runs/final/<run>/vllm_dense/ (HyDE pool, runs/dense-cont.sh, runs/dense-9b-cont.sh) and
runs/final/<run>/vllm_dense_title/ (title pool, runs/dense-title.sh). Nothing is scored here.
- Ranking: R@100, R@1000, R@5000, R@50000 (= share of the includes in the pool) and AP, as scripts/bm25_pubmed_search.py.
- Selection: records with p >= threshold. Threshold per model and pool by the rule of the paper (threshold_rule.py):
  highest score at which the 17 val reviews keep on average 95% of their abstract-level includes; val includes outside
  the pool's first 50,000 count as not kept. It needs only the Boolean val scores and the val rankings of the query.
- Tests: title minus HyDE per review, 95% bootstrap CI, paired randomization test, Holm over all tests of the file.
  0.8B: mean of 3 seeds per review.

  .venv/bin/python scripts/dense_title_compare.py
- Gains: PicoJev minus the order of the dense search (dense_rank) within each pool, same tests, own Holm family.
Outputs: results/dense_search/title_pool_per_review.csv, title_pool_tests.csv, title_pool_gains.csv, title_pool.md
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "src"), str(ROOT / "scripts"), str(ROOT / "release")]
import dense_search as ds  # noqa: E402
import expansion_dense as xd  # noqa: E402
from screener.metrics import holm, randomization_p, ranked as by_score  # noqa: E402
from screener.search import nearest  # noqa: E402
from threshold_rule import macro_threshold  # noqa: E402

R = ROOT / "runs" / "final"
OUT = ROOT / "results" / "dense_search"
T1 = ROOT / "data/raw/clef_tar_2019_task1_official"
K = 50_000
KS = (100, 1000, 5000, 50000)
RUNS = {f"0.8B s{s}": f"0.8B_cochrane_lr0.0001_dta_cont_seed{s}" for s in (1, 2, 3)}
RUNS["9B"] = "9B_cochrane_lr0.0001_dta_cont_seed1"
POOLS = {"HyDE": ("hyde-llama", "vllm_dense"), "title": ("title", "vllm_dense_title")}


def metrics(ranked, rel):
    hit = np.array([p in rel for p in ranked])
    pos = np.flatnonzero(hit) + 1
    m = {f"R@{k}": 100 * (pos <= k).sum() / len(rel) for k in KS}
    m["AP"] = 100 * (np.arange(1, len(pos) + 1) / pos).sum() / len(rel)
    return m


rel = {}
for name in ("abs", "content"):
    q = pd.read_csv(T1 / f"task1.test.{name}.intervention.2019.qrels", sep=r"\s+", header=None,
                    names=["topic", "it", "pmid", "rel"], dtype=str)
    rel[name] = q[q.rel == "1"].groupby("topic").pmid.apply(set).to_dict()

# thresholds: val, Boolean scores of the includes; -inf if the include is not in the pool's first 50,000
val = ds.reviews("val")
thr = {}
for pool, (query, _) in POOLS.items():
    top = {rid: {f"pmid:{p}" for p in np.load(xd.RUNOUT / f"{query}__{rid}.npz")["pmid"][:K]} for rid in val}
    for name, run in RUNS.items():
        v = pd.read_json(R / run / "vllm" / "val_scores.jsonl", lines=True)
        inc = v[v.label_abstract == 1]
        per = [[p if x in top[rid] else -np.inf for x, p in zip(g.record_id, g.p)] for rid, g in inc.groupby("review_id")]
        thr[name, pool] = macro_threshold(per)

def dense_order(d, query, rid):
    """The candidates d in the order of the dense search, ties by lower PMID."""
    z = np.load(ROOT / f"runs/expansion_dense/{query}__{rid}.npz")
    pmids = nearest(z["pmid"], z["score"], z["score"][len(d) - 1])[0].astype(str)
    assert set(pmids) == set(d.pmid), (query, rid)
    return d.set_index("pmid", drop=False).loc[pmids]


rows, missing, first = [], [], []
for name, run in RUNS.items():
    for pool, (query, sub) in POOLS.items():
        files = sorted((R / run / sub).glob("dense_test_*_scores.jsonl"))
        if len(files) < 20:
            missing.append(f"{name} {pool}: {len(files)} of 20 reviews scored")
            continue
        for f in files:
            d = pd.read_json(f, lines=True)
            assert len(d) == K and d.p.notna().all(), f
            rid = d.review_id.iloc[0]
            d["pmid"] = d.record_id.str.removeprefix("pmid:")
            ranked = by_score(d).pmid.tolist()
            kept = set(d[d.p >= thr[name, pool]].pmid)
            if name == "0.8B s1":   # the order of the dense search itself, the reference of each pool
                for lab in ("abs", "content"):
                    if rid in rel[lab]:
                        first.append(dict(m="MedCPT", pool=pool, labels=lab, review=rid,
                                          **metrics(dense_order(d, query, rid).pmid.tolist(), rel[lab][rid])))
            for lab in ("abs", "content"):
                if rid not in rel[lab]:
                    continue
                rows.append(dict(model=name, pool=pool, labels=lab, review=rid, **metrics(ranked, rel[lab][rid]),
                                 kept=len(kept), kept_includes=len(kept & rel[lab][rid]), n_rel=len(rel[lab][rid]),
                                 sens=100 * len(kept & rel[lab][rid]) / len(rel[lab][rid])))
if missing:
    print("not complete:", *missing, sep="\n  ")
df = pd.DataFrame(rows)
df["m"] = df.model.str.split().str[0]
cols = [f"R@{k}" for k in KS] + ["AP", "sens", "kept", "kept_includes"]
per = df.groupby(["m", "pool", "labels", "review"])[cols].mean().reset_index()   # 0.8B: mean of the seeds

per = pd.concat([per, pd.DataFrame(first)], ignore_index=True)   # MedCPT rows: no selection columns
per.to_csv(OUT / "title_pool_per_review.csv", index=False)
mean = per.groupby(["labels", "m", "pool"])[cols[:-2]].mean().round(1)
tot = per.groupby(["labels", "m", "pool"])[["kept", "kept_includes"]].sum().round(0).astype(int)
mean = mean.join(tot).join(per.groupby(["labels", "m", "pool"]).review.nunique().rename("n"))

tests = []
for (lab, m), g in per.groupby(["labels", "m"]):
    if g.pool.nunique() < 2 or m == "MedCPT":   # the two MedCPT orders are tested in FINDINGS 84
        continue
    a, b = g[g.pool == "title"].set_index("review"), g[g.pool == "HyDE"].set_index("review")
    for metric in cols[:-1]:
        dd = (a[metric] - b.loc[a.index, metric]).values
        ci = np.percentile(np.random.default_rng(0).choice(dd, (10_000, len(dd))).mean(1), [2.5, 97.5])
        tests.append(dict(labels=lab, model=m, metric=metric, n=len(dd), diff=dd.mean(), ci_low=ci[0], ci_high=ci[1],
                          title_better=f"{(dd > 0).sum()}/{len(dd)}", worse=f"{(dd < 0).sum()}/{len(dd)}",
                          p=randomization_p(dd)))
# PicoJev minus the order of the dense search, within each pool (the deltas of the paper's "Ranking the candidates")
rank_cols = [f"R@{k}" for k in KS[:-1]] + ["AP"]
gains = []
for (lab, pool), g in per.groupby(["labels", "pool"]):
    g = g.set_index(["m", "review"])
    if "MedCPT" not in g.index.get_level_values(0):
        continue
    base = g.loc["MedCPT"]
    for m in ("0.8B", "9B"):
        if m not in g.index.get_level_values(0):
            continue
        for metric in rank_cols:
            dd = (g.loc[m][metric] - base.loc[g.loc[m].index, metric]).values
            ci = np.percentile(np.random.default_rng(0).choice(dd, (10_000, len(dd))).mean(1), [2.5, 97.5])
            gains.append(dict(labels=lab, pool=pool, model=m, metric=metric, n=len(dd), medcpt=base[metric].mean(),
                              picojev=g.loc[m][metric].mean(), diff=dd.mean(), ci_low=ci[0], ci_high=ci[1],
                              better=f"{(dd > 0).sum()}/{len(dd)}", p=randomization_p(dd)))
gains = pd.DataFrame(gains)
if len(gains):
    gains["p_holm"] = holm(gains.p)
    gains.to_csv(OUT / "title_pool_gains.csv", index=False)
tests = pd.DataFrame(tests)
if len(tests):
    tests["p_holm"] = holm(tests.p)
    tests.to_csv(OUT / "title_pool_tests.csv", index=False)

L = ["# PicoJev on the dense search without HyDE: title pool against HyDE pool (20 intervention test reviews)", "",
     "First 50,000 records of MedCPT per review, query = review title (Query Encoder) or hypothetical study (Article "
     "Encoder, the paper's dense search), ranked by the same frozen models. Subtask 1 labels, macro over reviews, in %. "
     "R@50000 = share of the includes in the pool. sens = share of the includes with p >= threshold; kept and "
     "kept_includes = sums over the reviews (0.8B: mean of 3 seeds).", "",
     "Thresholds (val rule): " + "; ".join(f"{n} {p} {t:.4f}" for (n, p), t in thr.items()), "",
     mean.to_markdown(), ""]
if missing:
    L += ["Not complete: " + "; ".join(missing), ""]
if len(tests):
    L += [f"## Title pool minus HyDE pool (points; 95% bootstrap CI over reviews, paired randomization test, Holm over "
          f"the {len(tests)} tests)", "", tests.round(3).to_markdown(index=False)]
if len(gains):
    L += ["", f"## PicoJev minus the order of the dense search, within each pool (as above; Holm over the {len(gains)} "
          "tests)", "", gains.round(3).to_markdown(index=False)]
(OUT / "title_pool.md").write_text("\n".join(L) + "\n")
print("\n".join(L))
