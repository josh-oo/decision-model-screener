"""Dense search + model screening vs the standard benchmark setting (model ranks the Boolean candidate set), for one
review, and the top-ranked records outside the Boolean set (unjudged by CLEF), checked against the review's Cochrane
reference lists.

  .venv/bin/python scripts/expansion_dense_compare.py --review CD005139

Inputs: runs/expansion_dense/screen/<review>__top<n>.jsonl (scripts/expansion_dense_screen.py, same model) and the
model's saved val scores on the Boolean set (runs/<stage-2 run>/val_scores, last step). Labels: CLEF TAR val qrels
(abstract and content level). Records outside the Boolean set are unjudged: counted as not included (lower bound),
or left out ("judged only", which shows ranking quality on the judged records).
Cochrane references: data/processed/cochrane/references.jsonl, the review's own version (CLEF topic DOI), matched by
PMID, else by exact normalized title. Excluded studies there were excluded after full text, so they passed title/abstract
screening (abstract-level relevant).
Output: results/expansion_dense/compare_<review>.json and unjudged_top_<review>.csv.
"""
import argparse, glob, json, re, sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "src"), str(ROOT / "scripts")]
import expansion_val as ev  # noqa: E402
from expansion_dense_screen import RUN2  # noqa: E402
from screening import metrics  # noqa: E402

READS = [100, 250, 500, 1000, 2000, 5000, 10000, 20000, 40000]


def norm(t):
    return re.sub(r"[^a-z0-9]+", " ", (t or "").lower()).strip()


def curve(order, gold, n_list):
    """Recall after reading the first r records (r in READS, capped at the list length), records to read for 95%/100%."""
    hit = np.cumsum([p in gold for p in order])
    out = {f"R@{r}": float(hit[min(r, len(order)) - 1] / len(gold)) for r in READS}
    for frac in (0.95, 1.0):
        need = int(np.ceil(frac * len(gold)))
        out[f"read_{int(frac * 100)}"] = int(np.searchsorted(hit, need) + 1) if hit[-1] >= need else None
    out["R@10%"] = float(hit[int(np.ceil(0.1 * n_list)) - 1] / len(gold))
    out["n"] = n_list
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--review", default="CD005139")
    ap.add_argument("--n", type=int, default=40000)
    ap.add_argument("--top", type=int, default=50, help="unjudged records to list")
    args = ap.parse_args()
    rid = args.review
    rv = ev.reviews()[rid]
    dense = pd.read_json(ROOT / "runs/expansion_dense/screen" / f"{rid}__top{args.n}.jsonl", lines=True, dtype={"pmid": str})
    saved = pd.read_json(sorted((RUN2 / "val_scores").glob("step-*.jsonl"))[-1], lines=True)
    saved = saved[saved.review_id == rid].assign(pmid=lambda d: d.record_id.str.removeprefix("pmid:"))
    texts = {json.loads(l)["pmid"]: json.loads(l) for l in
             open(ROOT / "data/processed/expansion_dense" / f"{rid}__hyde-opus__top{args.n}.jsonl")}
    boolean = set(saved.pmid)
    dense["in_boolean"] = dense.pmid.isin(boolean)
    res = {"review": rid, "boolean_n": len(boolean), "dense_n": len(dense),
           "boolean_in_dense": int(dense.in_boolean.sum())}

    # ranking by the model; ties by PMID as in the val metrics
    b_order = saved.sort_values(["p", "record_id"], ascending=[False, True]).pmid.tolist()
    d_order = dense.sort_values(["p", "pmid"], ascending=[False, True]).pmid.tolist()
    dj_order = [p for p in d_order if p in boolean]
    for level in ("abs", "content"):
        gold = rv[level]
        res[level] = {"includes": len(gold),
                      "boolean_model": curve(b_order, gold, len(b_order)),
                      "dense_model_unjudged_as_no": curve(d_order, gold, len(d_order)),
                      "dense_model_judged_only": curve(dj_order, gold, len(dj_order)),
                      "dense_retrieval_only": curve(dense.pmid.tolist(), gold, len(dense))}
        for name, order in (("boolean_model", b_order), ("dense_model_unjudged_as_no", d_order)):
            m = metrics(pd.Series([int(p in gold) for p in order]))
            res[level][name].update({k: float(v) for k, v in m.items()})

    # threshold view (LOO 95% threshold of this model)
    from expansion_dense_screen import loo_threshold
    thr = loo_threshold(saved_all := [json.loads(l) for l in open(sorted((RUN2 / "val_scores").glob("step-*.jsonl"))[-1])], rid)
    res["threshold"] = thr
    res["boolean_kept"] = int((saved.p >= thr).sum())
    res["boolean_kept_abs"] = int(saved[(saved.p >= thr) & saved.pmid.isin(rv["abs"])].shape[0])
    res["dense_kept"] = int((dense.p >= thr).sum())
    res["dense_kept_outside_boolean"] = int(((dense.p >= thr) & ~dense.in_boolean).sum())
    res["dense_kept_abs"] = int(dense[(dense.p >= thr) & dense.pmid.isin(rv["abs"])].shape[0])

    # Cochrane reference lists of this review version
    topic = (ev.TAR / "topics" / rid).read_text()
    doi = None
    for line in open(ROOT / "data/processed/cochrane/references.jsonl"):
        r = json.loads(line)
        if r["doi"].startswith(f"10.1002/14651858.{rid}."):
            doi, refs = r["doi"], r
    ref_pmid, ref_title = {}, {}
    for group in ("included", "excluded", "awaitingAssessmentStudies", "ongoingStudies"):
        for st in refs.get(group, []):
            for rep in st.get("reports", []):
                if rep.get("pmid"):
                    ref_pmid[str(rep["pmid"])] = (group, st["study"])
                if rep.get("title"):
                    ref_title[norm(rep["title"])] = (group, st["study"])
    res["cochrane_version"] = doi

    def cochrane(p):
        if p in ref_pmid:
            return ref_pmid[p]
        return ref_title.get(norm(texts[p]["title"]))   # exact normalized title (substring matching paired letters)

    # pubyear and entrez of the candidates
    want = set(int(p) for p in dense.pmid)
    year = {}
    for f in sorted(glob.glob(str(ROOT / "data/processed/pubmed_medcpt/pubmed26n*.npz"))):
        z = np.load(f)
        for p, y, e in zip(z["pmid"], z["pubyear"], z["entrez"]):
            if int(p) in want:
                year[str(p)] = (int(y), int(e))
    unj = dense[~dense.in_boolean].sort_values("p", ascending=False)
    rows = []
    for i, x in enumerate(unj.itertuples()):
        c = cochrane(x.pmid)
        rows.append({"model_rank_all": d_order.index(x.pmid) + 1, "pmid": x.pmid, "p": round(x.p, 4),
                     "dense_rank": x.dense_rank, "pubyear": year[x.pmid][0], "entrez": year[x.pmid][1],
                     "abstract": x.abstract, "cochrane": f"{c[0]}: {c[1]}" if c else "",
                     "title": texts[x.pmid]["title"]})
    unjdf = pd.DataFrame(rows)
    kept = unjdf[unjdf.p >= thr]
    res["unjudged_kept"] = len(kept)
    res["unjudged_kept_in_cochrane"] = kept.cochrane.ne("").sum().item()
    res["unjudged_kept_cochrane_groups"] = kept[kept.cochrane.ne("")].cochrane.str.split(":").str[0].value_counts().to_dict()
    res["unjudged_all_in_cochrane"] = unjdf.cochrane.ne("").sum().item()
    res["unjudged_top50_in_cochrane"] = unjdf.head(50).cochrane.ne("").sum().item()
    # Cochrane-listed studies in the dense list but not in the Boolean set (missed by the Boolean search?)
    out = ROOT / "results" / "expansion_dense"
    unjdf.head(500).to_csv(out / f"unjudged_top_{rid}.csv", index=False)
    (out / f"compare_{rid}.json").write_text(json.dumps(res, indent=1))
    print(json.dumps(res, indent=1))
    pd.set_option("display.width", 250, "display.max_colwidth", 110)
    print(unjdf.head(args.top)[["model_rank_all", "pmid", "p", "dense_rank", "pubyear", "cochrane", "title"]].to_string(index=False))


if __name__ == "__main__":
    main()
