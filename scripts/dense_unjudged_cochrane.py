"""Free check of the unjudged records of the search without a Boolean query (FINDINGS entry 43): which records in the
top 50k outside the CLEF Boolean set are in the review's Cochrane reference lists (included, excluded, awaiting
assessment, ongoing), and did the final 0.8B keep them at the val-fitted 95% threshold.

  .venv/bin/python scripts/dense_unjudged_cochrane.py

Matching as entry 31 (scripts/expansion_dense_compare.py): by PMID, else exact normalized title, but stricter: a
title match counts only for Cochrane reports without PMID, and only if the title occurs once in the review's top 50k
and has >= 4 words (generic titles such as "Chronic prostatitis." matched 25 records). Reference lists:
data/processed/cochrane/references.jsonl, the LATEST version of each review on the Cochrane site (not necessarily the
version CLEF used; the sanity check below shows how well each version matches CLEF's labels).
Excluded studies were excluded after full text, so their reports passed title/abstract screening: CLEF labels them
abstract-level include (entry 31). Included -> relevant at both levels.
Also: Cochrane reports (with PMID) missing from the Boolean set, and whether they are in the top 50k or outside the
review's CLEF Entrez-date range.
Outputs: results/dense_search/unjudged_cochrane.csv (one row per matched unjudged record),
unjudged_cochrane_reviews.csv (per review), unjudged_cochrane.md.
"""
import glob, json, re, sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "scripts")]
import dense_search as ds  # noqa: E402

GROUPS = ("included", "excluded", "awaitingAssessmentStudies", "ongoingStudies")
SEEDS = (1, 2, 3)
OUT = ds.OUT


def norm(t):
    return re.sub(r"[^a-z0-9]+", " ", (t or "").lower()).strip()


def title_of(row):
    q = row["question"]["instructions"]
    return json.loads(q.split("Record:\n", 1)[1]).get("title", "")


def main():
    refs = {}
    for line in open(ROOT / "data/processed/cochrane/references.jsonl"):
        r = json.loads(line)
        refs[r["doi"].split(".")[2]] = r
    thr = pd.read_csv(OUT / "per_review.csv")
    thr = thr[thr.target == 0.95].set_index(["review", "seed"]).t_dense

    rvs = {s: ds.reviews(s) for s in ds.SPLITS}
    btitle = {}  # (review, pmid) -> normalized title of the Boolean-set records (benchmark rows)
    for s in ds.SPLITS:
        for line in open(ds.BENCH / f"{s}.jsonl"):
            r = json.loads(line)
            rid, rec = r["id"].split("|")
            btitle[rid, rec.removeprefix("pmid:")] = norm(title_of(r))
    missing_all = {}  # (split, rid) -> set of Cochrane PMIDs not in the Boolean set (included / excluded)
    matched, per_review = [], []
    for s, rv in rvs.items():
        for rid, r in rv.items():
            ref = refs[rid]
            by_pmid, by_title = {}, {}
            for g in GROUPS:
                for st in ref.get(g, []):
                    for rep in st.get("reports", []):
                        if rep.get("pmid"):
                            by_pmid[str(rep["pmid"])] = (g, st["study"])
                        elif rep.get("title"):  # title only for reports without PMID
                            by_title[norm(rep["title"])] = (g, st["study"])
            # sanity: how well does this version match CLEF's labels (Boolean set, by PMID or title)
            inc_pm = {p for p, (g, _) in by_pmid.items() if g == "included"}
            exc_pm = {p for p, (g, _) in by_pmid.items() if g == "excluded"}
            con = r["content"]
            inc_t = {t for t, (g, _) in by_title.items() if g == "included"}
            con_hit = sum(pm in inc_pm or btitle.get((rid, pm)) in inc_t for pm in con)
            meta = [json.loads(l) for l in open(ds.ROWS / f"dense_{s}_{rid}.meta.jsonl")]
            titles = [title_of(json.loads(l)) for l in open(ds.ROWS / f"dense_{s}_{rid}.jsonl")]
            p = {}
            for seed in SEEDS:
                f = ds.RUNS / f"0.8B_cochrane_lr0.0001_dta_seed{seed}" / "vllm_dense" / f"dense_{s}_{rid}_scores.jsonl"
                p[seed] = dict(zip(*zip(*[(d["record_id"], d["p"]) for d in map(json.loads, open(f))])))
            top = {m["record_id"].removeprefix("pmid:") for m in meta}
            n_title = pd.Series([norm(t) for t in titles]).value_counts()
            n_unj = n_match = 0
            for m, t in zip(meta, titles):
                if m["in_boolean"]:
                    continue
                n_unj += 1
                pm = m["record_id"].removeprefix("pmid:")
                hit, how = by_pmid.get(pm), "pmid"
                if hit is None:
                    nt = norm(t)  # unique in the review's top 50k and >= 4 words, else generic ("Chronic prostatitis.")
                    ok = nt and n_title[nt] == 1 and len(nt.split()) >= 4
                    hit, how = by_title.get(nt) if ok else None, "title"
                if hit is None:
                    continue
                n_match += 1
                ps = [p[sd][m["record_id"]] for sd in SEEDS]
                matched.append({"split": s, "review": rid, "pmid": pm, "group": hit[0], "study": hit[1], "match": how,
                                "dense_rank": m["dense_rank"], "p_mean": round(float(np.mean(ps)), 4),
                                "kept_seeds": sum(pv >= thr[rid, sd] for pv, sd in zip(ps, SEEDS)), "title": t})
            miss = {pm for pm in inc_pm | exc_pm if pm not in r["boolean"]}
            missing_all[s, rid] = miss
            per_review.append({
                "split": s, "review": rid, "cochrane_version": ref["doi"].split(".")[-1],
                "clef_content_includes": len(con),
                "clef_content_in_cochrane_included": round(con_hit / len(con), 3) if con else np.nan,  # PMID or title
                "cochrane_reports_pmid": len(inc_pm | exc_pm),
                "cochrane_reports_in_boolean": len((inc_pm | exc_pm) & r["boolean"]),
                "cochrane_excluded_in_boolean_labelled_abs": (len(exc_pm & r["boolean"] & r["abs"]),
                                                              len(exc_pm & r["boolean"])),
                "cochrane_missing_from_boolean": len(miss),
                "missing_in_top50k": len(miss & top),
                "unjudged_in_top50k": n_unj, "unjudged_matched": n_match})

    # Entrez dates of the Cochrane reports missing from the Boolean set (are they in the review's date range?)
    want = {int(x) for v in missing_all.values() for x in v}
    entrez = {}
    for f in sorted(glob.glob(str(ROOT / "data/processed/pubmed_medcpt/pubmed26n*.npz"))):
        z = np.load(f)
        sel = np.isin(z["pmid"], list(want))
        for pm, e in zip(z["pmid"][sel], z["entrez"][sel]):
            entrez[str(pm)] = int(e)
    for row in per_review:
        a, b = (int(x.replace("-", "")) for x in rvs[row["split"]][row["review"]]["ed"])
        miss = missing_all[row["split"], row["review"]]
        row["missing_not_in_pubmed26"] = sum(pm not in entrez for pm in miss)
        row["missing_in_date_range"] = sum(pm in entrez and a <= entrez[pm] <= b for pm in miss)

    OUT.mkdir(parents=True, exist_ok=True)
    mt, pr = pd.DataFrame(matched), pd.DataFrame(per_review)
    mt.to_csv(OUT / "unjudged_cochrane.csv", index=False)
    pr.to_csv(OUT / "unjudged_cochrane_reviews.csv", index=False)
    print(pr.drop(columns=["cochrane_excluded_in_boolean_labelled_abs"]).to_string(index=False))
    print()
    if len(mt):
        print(mt.groupby(["split", "group"]).agg(n=("pmid", "size"), kept_all3=("kept_seeds", lambda k: (k == 3).sum()),
                                                  kept_any=("kept_seeds", lambda k: (k > 0).sum())).to_string())
        print()
        print(mt.drop(columns="title").to_string(index=False))


if __name__ == "__main__":
    main()
