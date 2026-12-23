"""Leakage check for Section 6 (dense search, CLEF TAR 2019 Subtask 1 labels) and Appendix app:synergy (SYNERGY+ test
vs ASReview): which evaluated records are training records of the final models, and what the tables are without them.

The leakage guard of the training data (release/screener/data.py held_out_records) removes the records of the Boolean
searches of the CLEF TAR 2019 val/test reviews. It does not cover (a) the dense candidates outside the Boolean searches,
which include the Subtask 1 includes that the Boolean searches did not retrieve, and (b) the SYNERGY+ test records.

No model run and no re-scoring: training rows, label files and the frozen score files only.
- Training rows of the final models: data/release/rows/cochrane/train (stage 1) and data/release/rows/dta/train
  (stage 2), every record a PMID.
- Section 6: runs/final/{0.8B seed 1-3, 9B}_cochrane_lr0.0001_dta_cont*/vllm_dense (20 test reviews, 50,000 candidates
  each), Subtask 1 test labels (data/raw/clef_tar_2019_task1_official), Boolean sets (data/raw/intervention.*.qrels).
  Match by PMID (candidates and training records are PubMed records). Metrics as scripts/dense_lagopoulos_compare.py;
  "clean" = every candidate that is a training record (any label, either stage) removed from all three orders and from
  the labels. Thresholds: results/dense_search/cont_per_review.csv (t_dense).
- Expert assessment: the 50,000 register candidates (vllm_register) and the two lists of 30 records
  (results/register_picojev/top30_*.csv), match by PMID.
- SYNERGY+: the records of scripts/synergyplus_asreview_compare.py (33,001); training records = meta "leak" >= 0
  (scripts/synergy_test_rows.py: PMID or normalized title). "clean" = these records removed from N, from the includes
  and from every order, also from the published ASReview orders (their start exclude is not identifiable and stays).

  .venv/bin/python scripts/leakage_search_synergy.py   -> results/leakage_search_synergy/
"""
import collections, glob, io, json, os, sys, zipfile
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "release"))
from screener.metrics import holm, randomization_p, ranked, ranked_metrics  # noqa: E402
from screener.search import nearest  # noqa: E402

R = ROOT / "runs" / "final"
# DENSE_POOL=title (2026-12-16; FINDINGS 87): Section 6 as the paper has it since then, candidates = top 50,000 of MedCPT
# with the review title, threshold = the model's threshold of the standard setting (val Boolean scores, threshold_rule.py).
# Outputs in results/leakage_search_synergy/title/. Default: HyDE pool with its dense thresholds (FINDINGS 80).
TITLE = os.environ.get("DENSE_POOL") == "title"
DSUB = "vllm_dense_title" if TITLE else "vllm_dense"
OUT = ROOT / "results" / "leakage_search_synergy" / ("title" if TITLE else "")
OUT.mkdir(parents=True, exist_ok=True)
RUNS = {f"0.8B s{s}": f"0.8B_cochrane_lr0.0001_dta_cont_seed{s}" for s in (1, 2, 3)}
RUNS["9B"] = "9B_cochrane_lr0.0001_dta_cont_seed1"
L = ["# Leakage check: dense search (Section 6) and SYNERGY+ (Appendix app:synergy)", ""]


def dense_order(d, query, rid):
    """The candidates d in the order of the dense search, ties by lower PMID."""
    z = np.load(ROOT / f"runs/expansion_dense/{query}__{rid}.npz")
    pmids = nearest(z["pmid"], z["score"], z["score"][len(d) - 1])[0].astype(str)
    assert set(pmids) == set(d.pmid), (query, rid)
    return d.set_index("pmid", drop=False).loc[pmids]


def say(*lines):
    for line in lines:
        print(line)
        L.append(line)


# ---------------------------------------------------------------- training records of the final models
train = collections.defaultdict(list)  # pmid -> [(stage, training review, label)]
for stage in ("cochrane", "dta"):
    d = ROOT / "data/release/rows" / stage
    with open(d / "train.jsonl") as f, open(d / "train.meta.jsonl") as fm:
        for line, mline in zip(f, fm, strict=True):
            m = json.loads(mline)
            kind, pmid = m["record_id"].split(":", 1)
            assert kind == "pmid"
            train[pmid].append((stage, m["review_id"], int(json.loads(line)["target"]["yes"] >= 0.5)))
say(f"Training records of the final models: {sum(map(len, train.values())):,} rows, {len(train):,} distinct PMIDs.", "")

# ---------------------------------------------------------------- Section 6
T1 = ROOT / "data/raw/clef_tar_2019_task1_official"


def qrels(f):
    return pd.read_csv(f, sep=r"\s+", header=None, names=["topic", "it", "pmid", "rel"], dtype=str)


s1 = {n: qrels(T1 / f"task1.test.{n}.intervention.2019.qrels").groupby("topic").pmid.apply(set).to_dict()
      for n in ("abs", "content")}
t2 = {n: qrels(ROOT / f"data/raw/intervention.{n}.qrels") for n in ("abs", "content")}
cuts = pd.read_csv(ROOT / "results/dense_search/cont_per_review.csv").groupby(["model", "seed"]).t_dense.first()
if TITLE:
    sys.path.insert(0, str(ROOT / "scripts"))
    from threshold_rule import macro_threshold_df  # noqa: E402
    for name, run in RUNS.items():
        v = pd.read_json(R / run / "vllm" / "val_scores.jsonl", lines=True)
        cuts["9B" if name == "9B" else "0.8B", 1 if name == "9B" else int(name[-1])] = macro_threshold_df(v[v.label_abstract == 1])
    print("thresholds:", cuts.round(4).to_dict())
KS = (100, 1000, 5000)


def metrics(ranked, rel):
    hit = np.array([p in rel for p in ranked])
    pos = np.flatnonzero(hit) + 1
    m = {f"R@{k}": 100 * (pos <= k).sum() / len(rel) for k in KS}
    m["MAP"] = 100 * (np.arange(1, len(pos) + 1) / pos).sum() / len(rel)
    return m


dense = {name: {pd.read_json(f, lines=True).review_id.iloc[0]: pd.read_json(f, lines=True)
                for f in sorted((R / run / DSUB).glob("dense_test_*_scores.jsonl"))} for name, run in RUNS.items()}
revs = sorted(dense["9B"])
assert len(revs) == 20
counts, shared, mrows, sel = [], [], [], []
for rid in revs:
    d = dense["0.8B s1"][rid].assign(pmid=lambda x: x.record_id.str.removeprefix("pmid:"))
    cand = set(d.pmid)
    b = t2["abs"][t2["abs"].topic == rid]
    boolean = set(b.pmid)
    leaked = cand & train.keys()
    c = dict(review=rid, candidates=len(cand), cand_in_boolean=len(cand & boolean),
             cand_trained=len(leaked), cand_trained_in_boolean=len(leaked & boolean),
             cand_trained_pos=sum(any(l for _, _, l in train[p]) for p in leaked),
             cand_trained_stage1=sum(any(s == "cochrane" for s, _, _ in train[p]) for p in leaked),
             cand_trained_stage2=sum(any(s == "dta" for s, _, _ in train[p]) for p in leaked),
             boolean_trained=len(boolean & train.keys()))
    for n in ("abs", "content"):
        inc = s1[n].get(rid, set())
        inc2 = set(t2[n][(t2[n].topic == rid) & (t2[n].rel == "1")].pmid)
        extra = inc - inc2
        assert not extra & boolean and inc2 <= inc
        tr = {p for p in extra if p in train}
        c |= {f"s1_{n}": len(inc), f"extra_{n}": len(extra), f"extra_{n}_cand": len(extra & cand),
              f"extra_{n}_trained": len(tr), f"extra_{n}_trained_pos": sum(any(l for _, _, l in train[p]) for p in tr),
              f"extra_{n}_cand_trained": len(tr & cand),
              f"boolean_inc_{n}_trained": len(inc2 & train.keys())}
        if n == "abs":
            for p in sorted(tr):
                for stage, trev, lab in train[p]:
                    shared.append(dict(review=rid, pmid=p, among_candidates=p in cand, stage=stage, train_review=trev,
                                       train_label=lab, content_include=p in s1["content"].get(rid, set())))
    counts.append(c)
    # metrics on all candidates and without the training records
    for name in RUNS:
        x = dense[name][rid].assign(pmid=lambda x: x.record_id.str.removeprefix("pmid:"))
        assert set(x.pmid) == cand
        orders = {name: ranked(x)}
        if name == "0.8B s1":
            orders["MedCPT"] = dense_order(x, "title" if TITLE else "hyde-llama", rid)
        for rk, o in orders.items():
            for n in ("abs", "content"):
                rel = s1[n].get(rid)
                if not rel:
                    continue
                mrows.append(dict(ranking=rk, review=rid, labels=n, variant="all", **metrics(o.pmid.tolist(), rel)))
                rel_c = rel - leaked
                if rel_c:
                    mrows.append(dict(ranking=rk, review=rid, labels=n, variant="clean",
                                      **metrics([p for p in o.pmid if p not in leaked], rel_c)))
        # selection at the fixed threshold (Figure fig:search-venn)
        t = cuts["9B", 1] if name == "9B" else cuts["0.8B", int(name[-1])]
        k = x[x.p >= t]
        inc, extra_c = s1["abs"][rid], (s1["abs"][rid] - boolean) & cand
        tr_pos = {p for p in extra_c if p in train and any(l for _, _, l in train[p])}
        tr_neg = {p for p in extra_c if p in train} - tr_pos
        kp = set(k.pmid)
        sel.append(dict(model=name[:4].strip(), run=name, review=rid, selected=len(k), selected_inc=len(kp & inc),
                        selected_clean=len(kp - leaked), selected_inc_clean=len((kp & inc) - leaked),
                        extra=len(extra_c), extra_sel=len(kp & extra_c),
                        extra_trpos=len(tr_pos), extra_trpos_sel=len(kp & tr_pos),
                        extra_trneg=len(tr_neg), extra_trneg_sel=len(kp & tr_neg)))
counts = pd.DataFrame(counts)
counts.to_csv(OUT / "search_counts_per_review.csv", index=False)
shared = pd.DataFrame(shared)
shared.to_csv(OUT / "search_shared_includes.tsv", sep="\t", index=False)
tot = counts.drop(columns="review").sum()

say("## Section 6: dense candidates of the 20 intervention test reviews", "",
    f"- Candidates: {tot.candidates:,} (20 x 50,000), {tot.cand_in_boolean:,} inside the Boolean searches.",
    f"- Guard holds inside the Boolean searches: {tot.boolean_trained} of the Boolean-set records and "
    f"{tot.cand_trained_in_boolean} of the candidates inside them are training records.",
    f"- Candidates that are training records (all outside the Boolean searches): {tot.cand_trained:,} "
    f"({100 * tot.cand_trained / (tot.candidates - tot.cand_in_boolean):.2f}% of the candidates outside); "
    f"{tot.cand_trained_pos:,} of them with a positive training label; stage 1 Cochrane {tot.cand_trained_stage1:,}, "
    f"stage 2 CLEF TAR {tot.cand_trained_stage2:,}.", "",
    "| Subtask 1 includes | abstract level | content level |", "|---|---|---|",
    f"| all | {tot.s1_abs:,} | {tot.s1_content:,} |",
    f"| includes of the Boolean searches that are training records | {tot.boolean_inc_abs_trained} | {tot.boolean_inc_content_trained} |",
    f"| outside the Boolean searches | {tot.extra_abs} | {tot.extra_content} |",
    f"| of these, training records | {tot.extra_abs_trained} | {tot.extra_content_trained} |",
    f"| of these, with a positive training label | {tot.extra_abs_trained_pos} | {tot.extra_content_trained_pos} |",
    f"| outside the Boolean searches and among the candidates | {tot.extra_abs_cand} | {tot.extra_content_cand} |",
    f"| of these, training records | {tot.extra_abs_cand_trained} | {tot.extra_content_cand_trained} |", "")
if len(shared):
    sc = shared[shared.among_candidates].drop_duplicates(["review", "pmid"])
    pr = counts.set_index("review")[["extra_abs_cand", "extra_abs_cand_trained"]].query("extra_abs_cand_trained > 0")
    say("Per review (abstract level, among the candidates): includes outside the Boolean search / training records: "
        + ", ".join(f"{r} {a}/{b}" for r, a, b in pr.itertuples()) + ".", "")
    top = (shared[shared.among_candidates].groupby(["review", "train_review", "stage"]).pmid.nunique()
           .sort_values(ascending=False).head(12).reset_index(name="shared_includes"))
    say("Training reviews that share the most of these includes with a test review:", "", top.to_markdown(index=False), "",
        f"Training labels of the {len(sc)} shared includes: "
        f"{shared[shared.among_candidates].groupby('pmid').train_label.max().value_counts().to_dict()} (1 = positive in "
        f"at least one training review); from {shared[shared.among_candidates].train_review.nunique()} training reviews.", "")

m = pd.DataFrame(mrows)
m["system"] = m.ranking.str.replace(r" s\d$", "", regex=True)
M = ["R@100", "R@1000", "R@5000", "MAP"]
pr = m.groupby(["labels", "variant", "system", "review"])[M].mean()  # 0.8B: mean over the 3 seeds
pr.reset_index().to_csv(OUT / "search_metrics_per_review.csv", index=False)
tab = pr.groupby(["labels", "variant", "system"])[M].mean().round(1)
tab["n"] = pr.groupby(["labels", "variant", "system"]).size()
say("Table tab:subtask1 on all candidates and without the training records (macro over reviews, %):", "",
    tab.reset_index().to_markdown(index=False), "")
tests = []
for labels in ("abs", "content"):
    for variant in ("all", "clean"):
        for sys_ in ("0.8B", "9B"):
            for metric in M:
                dd = (pr.loc[labels, variant, sys_][metric] - pr.loc[labels, variant, "MedCPT"][metric]).dropna().values
                lo, hi = np.percentile(np.random.default_rng(0).choice(dd, (10_000, len(dd))).mean(1), [2.5, 97.5])
                tests.append(dict(labels=labels, variant=variant, system=sys_, metric=metric, n=len(dd), diff=dd.mean(),
                                  ci_low=lo, ci_high=hi, p=randomization_p(dd)))
tests = pd.DataFrame(tests)
tests["p_holm"] = tests.groupby("variant").p.transform(lambda p: holm(p))  # 16 tests per variant, as FINDINGS 68
tests.to_csv(OUT / "search_tests.csv", index=False)
say("PicoJev order minus MedCPT order, abstract level (95% bootstrap CI over reviews, randomization test, Holm over the "
    "16 tests of each variant):", "", tests[tests.labels == "abs"].round(4).to_markdown(index=False), "")

sel = pd.DataFrame(sel)
sel.to_csv(OUT / "search_selection_per_review.csv", index=False)
g = sel.groupby(["model", "run"]).sum(numeric_only=True).groupby("model").mean()
say("Records selected at the fixed threshold, totals over the 20 reviews (0.8B: mean of 3 seeds). Boolean searches: "
    f"{len(t2['abs']):,} records, {(t2['abs'].rel == '1').sum()} abstract-level includes, no training record.", "",
    "| | 0.8B | 9B |", "|---|---|---|",
    *(f"| {lab} | {g.loc['0.8B', c]:,.1f} | {g.loc['9B', c]:,.1f} |" for lab, c in [
        ("selected records", "selected"), ("abstract-level includes among them", "selected_inc"),
        ("selected records, training records removed", "selected_clean"),
        ("abstract-level includes among them, training records removed", "selected_inc_clean"),
        ("includes outside the Boolean search among the candidates", "extra"), ("of these selected", "extra_sel"),
        ("... that are positives in training", "extra_trpos"), ("of these selected", "extra_trpos_sel"),
        ("... that are only negatives in training", "extra_trneg"), ("of these selected", "extra_trneg_sel")]), "")

# ---------------------------------------------------------------- SYNERGY+ (Appendix app:synergy)
import synergy_dataset.base as B  # noqa: E402

SYN = ROOT / "data/raw/synergy/synergy-dataset-plus"
SIM = zipfile.ZipFile(ROOT / "data/raw/synergyplus_osf/synergy_plus_asreview_simulations.zip")
OURS = {"OneJev-0.8B": ["base_0.8B_seed0"], "PicoJev-0.8B": [f"0.8B_cochrane_lr0.0001_dta_cont_seed{s}" for s in (1, 2, 3)],
        "OneJev-4B": ["base_4B_seed0"], "PicoJev-4B": ["4B_cochrane_lr0.0001_dta_cont_seed1"],
        "OneJev-9B": ["base_9B_seed0"], "PicoJev-9B": ["9B_cochrane_lr0.0001_dta_cont_seed1"]}
THEIRS = {"elas_u4": "ASReview TF-IDF", "elas_h3": "ASReview mxbai", "elas_l2": "ASReview e5"}


def their_frame(rid):  # as scripts/synergyplus_asreview_compare.py
    labels = B.Dataset(rid, path=SYN / rid).labels
    ids = []
    for zf in sorted(glob.glob(str(SYN / rid / "works_*.zip"))):
        with zipfile.ZipFile(zf) as z:
            for mem in z.namelist():
                for w in json.loads(z.read(mem)):
                    if (w.get("open_access") or {}).get("is_oa", False) and B._is_valid_abstract(w.get("abstract_inverted_index_cleaned")):
                        ids.append(w["id"].lower())
    return pd.DataFrame({"record_id": ids, "label": [labels[i]["label_included"] for i in ids]})


def both(y):
    r = ranked_metrics(np.asarray(y))
    return 100 * r["MAP"], 100 * r["WSS@95%"]


meta = pd.read_json(ROOT / "data/synergy_test/rows/benchmark/synergy_test.meta.jsonl", lines=True)
leak = meta.set_index(["review_id", "record_id"]).leak
scores = {run: pd.read_json(R / run / "vllm_synergy/synergy_test_scores.jsonl", lines=True)
          for runs in OURS.values() for run in runs}
srows, scount = [], []
for rid in sorted(meta.review_id.unique()):
    fr = their_frame(rid)
    fr["leak"] = leak.loc[[(rid, x) for x in fr.record_id]].values
    lk = set(fr.record_id[fr.leak >= 0])
    scount.append(dict(review=rid, records=len(fr), includes=int(fr.label.sum()), trained=len(lk),
                       trained_pos=int((fr.leak == 1).sum()), trained_includes=int(fr.label[fr.leak >= 0].sum())))
    n_c, r_c = len(fr) - len(lk), int(fr.label[fr.leak < 0].sum())
    for name, runs in OURS.items():
        res = {"all": [], "clean": []}
        for run in runs:
            s = scores[run]
            s = ranked(s[(s.review_id == rid) & s.record_id.isin(set(fr.record_id))])
            assert len(s) == len(fr)
            res["all"].append(both(s.label_final.astype(int)))
            res["clean"].append(both(s[~s.record_id.isin(lk)].label_final.astype(int)))
        for v, x in res.items():
            srows.append(dict(review=rid, system=name, variant=v, MAP=np.mean([a for a, _ in x]), WSS=np.mean([b for _, b in x])))
    for model, name in THEIRS.items():
        d = pd.read_csv(io.BytesIO(SIM.read(f"260609_final/{rid}/1_pos_prior(s)/1_neg_prior(s)/{model}_results.csv")))
        res = {"all": [], "clean": []}
        for _, gseed in d.groupby("seed"):
            gseed = gseed.sort_values("n_training_records")
            ids = fr.record_id.values[gseed.record_id]
            y = gseed.label.values
            rest_all = np.zeros(len(fr) - 2 - len(y), int)   # never screened: all excludes
            res["all"].append(both(np.r_[1, 0, y, rest_all]))
            # start include = the include that is not in the screened rows; start exclude unknown, kept
            start_inc = set(fr.record_id[fr.label == 1]) - set(ids)
            assert len(start_inc) == 1
            keep = np.array([i not in lk for i in ids])
            head = [0] if start_inc & lk else [1, 0]
            yc = np.r_[head, y[keep]]
            res["clean"].append(both(np.r_[yc, np.zeros(max(0, n_c - len(yc)), int)]))
            assert yc.sum() == r_c
        for v, x in res.items():
            srows.append(dict(review=rid, system=name, variant=v, MAP=np.median([a for a, _ in x]), WSS=np.median([b for _, b in x])))
sp = pd.DataFrame(srows)
best = sp[sp.system.isin(THEIRS.values())].groupby(["variant", "review"])[["MAP", "WSS"]].max().reset_index()
sp = pd.concat([sp, best.assign(system="ASReview best of three")])
sp.to_csv(OUT / "synergy_per_review.csv", index=False)
sc = pd.DataFrame(scount)
sc.to_csv(OUT / "synergy_counts_per_review.csv", index=False)
st = sc.drop(columns="review").sum()
order = [*OURS, *THEIRS.values(), "ASReview best of three"]
tab = sp.groupby(["system", "variant"])[["MAP", "WSS"]].mean().unstack("variant").round(1).loc[order]
tab.columns = [f"{a} {b}" for a, b in tab.columns]
say("## Appendix app:synergy: 23 SYNERGY+ test reviews, the records of the ASReview runs", "",
    f"- Records: {st.records:,}, content-level includes {st.includes}.",
    f"- Training records of the final models (PMID or normalized title): {st.trained} "
    f"({100 * st.trained / st.records:.2f}%), {st.trained_pos} with a positive training label, {st.trained_includes} are "
    f"includes of their SYNERGY+ review; in {int((sc.trained > 0).sum())} reviews, most in "
    f"{sc.sort_values('trained').review.iloc[-1]} ({sc.trained.max()}).",
    f"- Full test split (FINDINGS 57): {int((meta.leak >= 0).sum())} of {len(meta):,} records.", "",
    "Table tab:synergy on all records and without the training records (mean over the 23 reviews; ASReview: per review "
    "the median over 10 runs, with the two start records first):", "", tab.reset_index().to_markdown(index=False), "")
tests = []
for v in ("all", "clean"):
    for metric in ("MAP", "WSS"):
        bb = sp[(sp.system == "ASReview best of three") & (sp.variant == v)].set_index("review")[metric]
        for name in ("PicoJev-0.8B", "PicoJev-4B", "PicoJev-9B"):
            dd = (sp[(sp.system == name) & (sp.variant == v)].set_index("review")[metric] - bb).values
            tests.append(dict(variant=v, metric=metric, system=name, diff=dd.mean(), better=f"{(dd > 0).sum()}/{len(dd)}",
                              p=randomization_p(dd)))
tests = pd.DataFrame(tests)
tests["p_holm"] = tests.groupby("variant").p.transform(lambda p: holm(p))  # 6 tests per variant, as FINDINGS 78
tests.to_csv(OUT / "synergy_tests.csv", index=False)
say("PicoJev minus ASReview best of three (randomization test, Holm over the 6 tests of each variant):", "",
    tests.round(4).to_markdown(index=False), "")
(OUT / "report.md").write_text("\n".join(L) + "\n")

# ---------------------------------------------------------------- Section 6, expert assessment (register candidates)
L2 = ["## Section 6, expert assessment: the 50,000 register candidates and the 50 records for the experts", ""]
reg = {n: pd.read_json(R / run / "vllm_register/register_scores.jsonl", lines=True)
       for n, run in (("PicoJev-0.8B", RUNS["0.8B s1"]), ("PicoJev-9B", RUNS["9B"]))}
rrows, lists = [], {}
for n, d in reg.items():
    d["pmid"] = d.record_id.astype(str).str.removeprefix("pmid:")
    d["trained"] = d.pmid.isin(train.keys())
    d["trained_pos"] = d.pmid.map(lambda p: any(l for _, _, l in train.get(p, [])))
    top = pd.read_csv(ROOT / f"results/register_picojev/top30_{n}.csv", dtype={"pmid": str})
    lists[n] = top.assign(trained=top.pmid.isin(train.keys()),
                          trained_pos=top.pmid.map(lambda p: any(l for _, _, l in train.get(p, []))))
    k = d[d.p >= 0.5]
    rrows.append(dict(model=n, candidates=len(d), cand_trained=int(d.trained.sum()), cand_trained_pos=int(d.trained_pos.sum()),
                      kept=len(k), kept_trained=int(k.trained.sum()), kept_trained_pos=int(k.trained_pos.sum()),
                      list=len(top), list_trained=int(lists[n].trained.sum()), list_trained_pos=int(lists[n].trained_pos.sum())))
rr = pd.DataFrame(rrows)
rr.to_csv(OUT / "register_counts.csv", index=False)
union = pd.concat(lists.values()).drop_duplicates("pmid")
union[union.trained][["pmid", "trained_pos", "title"]].to_csv(OUT / "register_list_trained.csv", index=False)
L += L2
say(rr.to_markdown(index=False), "",
    f"Of the {len(union)} records of the two lists together, {int(union.trained.sum())} are training records "
    f"({int(union.trained_pos.sum())} with a positive training label).", "")
for p in union[union.trained].pmid:
    say(f"- pmid {p}: " + "; ".join(f"{s} {rv} label {l}" for s, rv, l in train[p]))
(OUT / "report.md").write_text("\n".join(L) + "\n")
