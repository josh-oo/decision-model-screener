"""Our models vs the published ASReview LAB simulations of van der Kuil et al. (2026, SYNERGY+ preprint, Table 5), per
review, on the 23 SYNERGY+ test reviews and on exactly the records they simulated.

Their data (OSF https://doi.org/10.17605/OSF.IO/F7EMH, downloaded 2026-12-03 to data/raw/synergyplus_osf/):
synergy_plus_asreview_simulations.zip (sha256 f70f63a6...), one CSV per review and model (ELAS-u4 TF-IDF+SVM,
ELAS-h3 mxbai+SVM, ELAS-l2 multilingual-e5+SVM), 10 seeds, 1 random include + 1 random exclude as priors, the order in
which the remaining records were screened until all includes were found. paper_figures.ipynb holds their metric code.

Their records: synergy_dataset 2.2 Dataset.to_frame() (open access and an abstract of >= 20 words or >= 100
characters), row order = works_*.zip sorted by name, members in zip order; their record_id is the row index. The
mapping is checked: the label of every simulated row equals the label at that index (asserted below). Labels:
label_included (post-full-text). Their total_n_relevant_records is the include count without the positive prior.

WSS@95 (user, 2026-12-03: one definition for every system) is the standard one, Cohen et al. 2006, as
release/screener/metrics.ranked_metrics: R = every include, read = records until ceil(0.95 R) includes are found,
WSS = (N - read) / N - 0.05. For their runs the two priors count as read and found (they are screened records).
Sensitivity: "standard, priors excluded" removes both priors from N, R and the order (asreview-insights style).
Their own notebook (cell 20; "published") divides (1 + found) by total_n_relevant_records, which excludes the
positive prior, so recall can exceed 1, and reads screened = n_training_records / N, one record short; it reproduces
their Table 5 (printed below) but is not used for the comparison.
Ours: the vLLM scores of runs/synergy-test.sh restricted to the same records, ranked by p (ties by record_id),
standard WSS@95. Zero-shot: no label of the review is used; theirs uses 2 labels plus every label it screens.
Paired: ours - theirs per review, 95% bootstrap CI (paired_bootstrap.paired) and randomization p (metrics.randomization_p).

MAP (user, 2026-12-14: MAP column in Table tab:synergy; conventions fixed before the values were computed): average
precision of the reading order, metrics.ranked_metrics for every system. Theirs: the same order as for the standard
WSS@95 (positive prior first, negative prior second, then the screened records; the records after the last include are
all excludes and do not change AP), median over the 10 seeds; "best of three" is the per-review best MAP (chosen per
metric). Sensitivity: priors removed from the order and from R. Ours: as for WSS@95. Holm over the 6 tests of the table
(3 sizes x WSS@95, MAP), fine-tuned vs best of three. -> asreview_map_per_review.csv, asreview_table_tests.csv

  .venv/bin/python scripts/synergyplus_asreview_compare.py   -> results/synergy_test/asreview_{per_review,paired}.csv
"""
import glob, io, json, math, re, sys, zipfile
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "release"))
from paired_bootstrap import paired  # noqa: E402
from screener.metrics import randomization_p, ranked_metrics  # noqa: E402
import synergy_dataset.base as B  # noqa: E402

SYN = ROOT / "data/raw/synergy/synergy-dataset-plus"
SIM = zipfile.ZipFile(ROOT / "data/raw/synergyplus_osf/synergy_plus_asreview_simulations.zip")
RUNS, OUT = ROOT / "runs/final", ROOT / "results/synergy_test"
OURS = {"untrained 0.8B": ["base_0.8B_seed0"], "fine-tuned 0.8B": [f"0.8B_cochrane_lr0.0001_dta_cont_seed{s}" for s in (1, 2, 3)],
        "untrained 4B": ["base_4B_seed0"], "fine-tuned 4B": ["4B_cochrane_lr0.0001_dta_cont_seed1"],
        "untrained 9B": ["base_9B_seed0"], "fine-tuned 9B": ["9B_cochrane_lr0.0001_dta_cont_seed1"]}
THEIRS = {"elas_u4": "ASReview ELAS-u4", "elas_h3": "ASReview ELAS-h3", "elas_l2": "ASReview ELAS-l2"}


def their_frame(rid):
    """openalex ids and labels in the order of their record_id (Dataset.iter with the zips sorted by name)."""
    labels = B.Dataset(rid, path=SYN / rid).labels
    ids = []
    for zf in sorted(glob.glob(str(SYN / rid / "works_*.zip"))):
        with zipfile.ZipFile(zf) as z:
            for m in z.namelist():
                for w in json.loads(z.read(m)):
                    if (w.get("open_access") or {}).get("is_oa", False) and B._is_valid_abstract(w.get("abstract_inverted_index_cleaned")):
                        ids.append(w["id"].lower())
    return pd.DataFrame({"record_id": ids, "label": [labels[i]["label_included"] for i in ids]})


def sim(rid, model):
    return pd.read_csv(io.BytesIO(SIM.read(f"260609_final/{rid}/1_pos_prior(s)/1_neg_prior(s)/{model}_results.csv")))


def wss_published(g):
    g = g.sort_values("n_training_records")
    recall = (1 + g.label.cumsum().values) / g.total_n_relevant_records.iloc[0]
    hits = np.where(recall >= 0.95)[0]
    return 0.95 - (float(g.n_training_records.values[hits[0]] / g.total_n_records.iloc[0]) if len(hits) else 1.0)


def wss_priors_excluded(g, n, r):
    order = g.sort_values("n_training_records").label.values
    found, rr = np.cumsum(order), r - 1
    read = int(np.argmax(found >= math.ceil(0.95 * rr))) + 1 if rr > 0 else 0
    return (n - 2 - read) / (n - 2) - 0.05


def wss_standard(g, n, r):
    order = np.r_[1, 0, g.sort_values("n_training_records").label.values]   # priors first, both read
    found = np.cumsum(order)
    assert found[-1] == r                          # the simulation runs until every include is found
    read = int(np.argmax(found >= math.ceil(0.95 * r))) + 1
    return (n - read) / n - 0.05


# 1. Their metric code reproduces their Table 5 (all 114 reviews)
pub = []
for f in SIM.namelist():
    m = re.match(r"260609_final/([^/]+)/1_pos_prior\(s\)/1_neg_prior\(s\)/(elas_\w\d)_results\.csv$", f)
    if m:
        d = pd.read_csv(io.BytesIO(SIM.read(f)))
        pub += [{"review_id": m[1], "model": m[2], "seed": s, "wss": wss_published(g)} for s, g in d.groupby("seed")]
pub = pd.DataFrame(pub).groupby(["model", "review_id"]).wss.median()
print("Table 5 check (paper: u4 0.781, h3 0.801, l2 0.779):", pub.groupby("model").median().round(3).to_dict())

# 2. Per review on the test split
meta = pd.read_json(ROOT / "data/synergy_test/rows/benchmark/synergy_test.meta.jsonl", lines=True)
rows, sizes, maps = [], [], []
for rid in sorted(meta.review_id.unique()):
    fr = their_frame(rid)
    n, r = len(fr), int(fr.label.sum())
    for model, name in THEIRS.items():
        d = sim(rid, model)
        assert d.total_n_records.iloc[0] == n and d.total_n_relevant_records.iloc[0] == r - 1, rid
        assert (fr.label.values[d.record_id] == d.label.values).all(), f"{rid} {model}: record mapping"
        per_seed = [(wss_published(g), wss_standard(g, n, r)) for _, g in d.groupby("seed")]
        excl = [wss_priors_excluded(g, n, r) for _, g in d.groupby("seed")]
        orders = [g.sort_values("n_training_records").label.values for _, g in d.groupby("seed")]
        maps += [{"review_id": rid, "system": name, "definition": "standard",
                  "value": 100 * np.median([ranked_metrics(np.r_[1, 0, o])["MAP"] for o in orders])},
                 {"review_id": rid, "system": name, "definition": "standard, priors excluded",
                  "value": 100 * np.median([ranked_metrics(o)["MAP"] for o in orders])}]
        rows += [{"review_id": rid, "system": name, "definition": "published", "value": 100 * np.median([a for a, _ in per_seed])},
                 {"review_id": rid, "system": name, "definition": "standard", "value": 100 * np.median([b for _, b in per_seed])},
                 {"review_id": rid, "system": name, "definition": "standard, priors excluded", "value": 100 * np.median(excl)},
                 {"review_id": rid, "system": name, "definition": "standard, mean over seeds",
                  "value": 100 * np.mean([b for _, b in per_seed])}]
    keep = set(fr.record_id)
    for name, runs in OURS.items():
        vals, aps = [], []
        for run in runs:
            s = pd.read_json(RUNS / run / "vllm_synergy/synergy_test_scores.jsonl", lines=True)
            s = s[(s.review_id == rid) & s.record_id.isin(keep)]
            assert len(s) == n and s.label_final.sum() == r, (rid, run)
            m = ranked_metrics(s.sort_values(["p", "record_id"], ascending=[False, True]).label_final.astype(int))
            vals.append(m["WSS@95%"])
            aps.append(m["MAP"])
        rows.append({"review_id": rid, "system": name, "definition": "standard", "value": 100 * np.mean(vals)})
        maps.append({"review_id": rid, "system": name, "definition": "standard", "value": 100 * np.mean(aps)})
    sizes.append({"review_id": rid, "records": n, "includes": r, "records_all": int((meta.review_id == rid).sum())})
per = pd.DataFrame(rows)
# Most generous to them (user, 2026-12-03): per review the best of their three configurations (an oracle choice no
# single system of theirs makes), under their own definition.
best = per[per.system.isin(THEIRS.values())].groupby(["definition", "review_id"]).value.max().reset_index()
per = pd.concat([per, best.assign(system="ASReview best of three")])
OUT.mkdir(parents=True, exist_ok=True)
per.to_csv(OUT / "asreview_per_review.csv", index=False)
sizes = pd.DataFrame(sizes)
print(f"\nRecords: {sizes.records.sum():,} of {sizes.records_all.sum():,} (their filter), includes {sizes.includes.sum()}")

summ = per.groupby(["system", "definition"]).value.agg(["mean", "median"]).round(1)
print("\nWSS@95 (final labels), 23 test reviews, their records:\n" + summ.to_string())

pairs = []
for ours in OURS:
    a = per[(per.system == ours)].assign(level="final", metric="WSS@95%")[["level", "review_id", "metric", "value"]]
    for theirs in [*THEIRS.values(), "ASReview best of three"]:
        for dfn in ("standard", "published"):
            b = per[(per.system == theirs) & (per.definition == dfn)].assign(level="final", metric="WSS@95%")[["level", "review_id", "metric", "value"]]
            p = paired(a, b).reset_index()
            d = a.set_index("review_id").value - b.set_index("review_id").value
            pairs.append(p.assign(ours=ours, theirs=theirs, their_definition=dfn, rand_p=round(randomization_p(d.values), 4)))
pairs = pd.concat(pairs)[["ours", "theirs", "their_definition", "A", "B", "A-B", "CI low", "CI high", "A>B", "rand_p"]]
pairs.to_csv(OUT / "asreview_paired.csv", index=False)
print("\nOurs - theirs, WSS@95 (mean over reviews), 95% bootstrap CI, randomization p:\n" + pairs.to_string(index=False))

# Appendix test (user, 2026-12-03: most generous to them, strictest to us; one WSS definition for all): fine-tuned vs
# the per-review best of their three configurations, standard definition; randomization test over the 23 reviews, Holm
# over the 3 sizes.
from screener.metrics import holm  # noqa: E402
key = pairs[(pairs.theirs == "ASReview best of three") & (pairs.their_definition == "standard")
            & pairs.ours.str.startswith("fine-tuned")].set_index("ours")
key = key.assign(holm=holm(key.rand_p).round(4))
key.to_csv(OUT / "asreview_strict.csv")
print("\nStrict test (fine-tuned vs best of three, standard definition):\n" + key.to_string())

# MAP column of Table tab:synergy (2026-12-14) and one Holm correction over the 6 tests of the table.
mp = pd.DataFrame(maps)
bestm = mp[mp.system.isin(THEIRS.values())].groupby(["definition", "review_id"]).value.max().reset_index()
mp = pd.concat([mp, bestm.assign(system="ASReview best of three")])
mp.to_csv(OUT / "asreview_map_per_review.csv", index=False)
print("\nIncludes per review (min, median):", int(sizes.includes.min()), float(sizes.includes.median()))
print("\nMAP (final labels), 23 test reviews, their records:\n"
      + mp.groupby(["system", "definition"]).value.agg(["mean", "median"]).round(1).to_string())
tests = []
for metric, frame in (("WSS@95%", per), ("MAP", mp)):
    std = frame[frame.definition == "standard"].assign(level="final", metric=metric)[["system", "level", "review_id", "metric", "value"]]
    b = std[std.system == "ASReview best of three"].drop(columns="system")
    for ours in ("fine-tuned 0.8B", "fine-tuned 4B", "fine-tuned 9B"):
        a = std[std.system == ours].drop(columns="system")
        d = a.set_index("review_id").value - b.set_index("review_id").value
        tests.append(paired(a, b).reset_index().assign(ours=ours, rand_p=round(randomization_p(d.values), 4)))
tests = pd.concat(tests, ignore_index=True)[["metric", "ours", "A", "B", "A-B", "CI low", "CI high", "A>B", "rand_p"]]
tests = tests.assign(holm6=holm(tests.rand_p).round(4))
tests.to_csv(OUT / "asreview_table_tests.csv", index=False)
print("\nTable tab:synergy tests (fine-tuned vs best of three, Holm over 6):\n" + tests.to_string(index=False))
