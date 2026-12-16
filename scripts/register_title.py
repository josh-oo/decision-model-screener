"""Would the expert lists (results/register_picojev/top30_*.csv, FINDINGS 74) change with the dense search WITHOUT
HyDE (user, 2026-12-16)? Only the candidate pool changes: the top 50,000 of the pilot's one-sentence query through the
MedCPT Query Encoder (runs/gepa_pubmed/query.npz, scripts/gepa_pubmed_search.py QUERY_TEXT; the register has no review
title, this sentence is its counterpart) instead of the HyDE study through the Article Encoder. Same criteria, models,
scorer, date limit, register linking and selection of the 30 as scripts/register_picojev.py.

A record's score does not depend on the search, so only the title candidates that are not HyDE candidates are scored
(data/register_title/); the others keep their score of FINDINGS 74.

  .venv/bin/python scripts/register_title.py rows
  (score: runs/register-title.sh)
  .venv/bin/python scripts/register_title.py report      # -> results/register_picojev/title/
"""
import csv, glob, json, sys
from multiprocessing import Pool
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import register_picojev as rp  # noqa: E402
from register_picojev import K, MODELS, N_LIST, RID, ROOT, RUNS, SPLIT, TRIAL, g, row, xd  # noqa: E402

DATA = ROOT / "data" / "register_title"
ROWS = DATA / "rows" / "benchmark"
RUNOUT = ROOT / "runs" / "register_title"
OUT = ROOT / "results" / "register_picojev" / "title"
TAG = "_register_title"


def pools():
    t = [str(p) for p in np.load(ROOT / "runs" / "gepa_pubmed" / "query.npz")["pmid"]]
    h = [str(p) for p in np.load(rp.RUNOUT / f"hyde-{rp.GEN}.npz")["pmid"]]
    return t, h


def cmd_rows():
    t, h = pools()
    old = set(h[:K])
    pm = [p for p in t[:K] if p not in old]
    want = set(pm)
    jobs = []
    for f in sorted(glob.glob(str(xd.EMB / "pubmed26n*.npz"))):
        hit = [str(p) for p in np.load(f)["pmid"] if str(p) in want]
        if hit:
            jobs.append((Path(f).name.replace(".npz", ".xml.gz"), hit))
    text = {}
    with Pool(24) as pool:
        for d in pool.imap_unordered(rp.parse, jobs):
            text.update(d)
    assert want <= set(text), f"{len(want - set(text))} PMIDs without text"
    criteria = g.CRITERIA.read_text().strip()
    ROWS.mkdir(parents=True, exist_ok=True)
    rank = {p: i + 1 for i, p in enumerate(t[:K])}
    with open(ROWS / f"{SPLIT}.jsonl", "w") as fr, open(ROWS / f"{SPLIT}.meta.jsonl", "w") as fm:
        for p in pm:
            fr.write(json.dumps(row(RID, f"pmid:{p}", "abstract", criteria, text[p], 0), ensure_ascii=False) + "\n")
            fm.write(json.dumps({"review_id": RID, "record_id": f"pmid:{p}", "label_source": "abstract",
                                 "label_abstract": -1, "label_final": -1, "dense_rank": rank[p]}) + "\n")
    RUNOUT.mkdir(parents=True, exist_ok=True)
    rec = {p: {"title": text[p]["title"], "abstract": text[p]["abstract"]} for p in pm}
    (RUNOUT / "texts.json").write_text(json.dumps(rec, ensure_ascii=False))
    print(f"{len(pm):,} new rows ({sum(bool(text[p]['abstract']) for p in pm):,} with abstract); "
          f"{K - len(pm):,} title candidates are HyDE candidates and keep their score")


def cmd_report():
    how, studies, findable = rp.register_links()
    t, h = pools()
    trank = {p: i + 1 for i, p in enumerate(t)}
    hrank = {p: i + 1 for i, p in enumerate(h)}
    pool = t[:K]
    text = json.loads((rp.RUNOUT / "texts.json").read_text())
    text.update(json.loads((RUNOUT / "texts.json").read_text()))
    found = set().union(*(studies.get(p, set()) for p in pool))
    out = {"k": K, "query": g.QUERY_TEXT, "title_candidates_also_hyde_candidates": len(set(pool) & set(h[:K])),
           "dense_study_recall_at_k": round(100 * len(found) / len(findable), 2)}
    OUT.mkdir(parents=True, exist_ok=True)
    for name, run in MODELS.items():
        p = {}
        for tag in (rp.TAG, TAG):
            for l in open(RUNS / run / f"vllm{tag}" / f"{SPLIT}_scores.jsonl"):
                r = json.loads(l)
                p[r["record_id"][5:]] = r["p"]
        assert set(pool) <= set(p), f"{name}: {len(set(pool) - set(p))} title candidates without score"
        kept = sorted((q for q in pool if p[q] >= 0.5), key=lambda q: (-p[q], trank[q]))
        miss = [q for q in kept if q not in how]
        trial = [q for q in miss if TRIAL.search(text[q]["title"] + " " + (text[q]["abstract"] or ""))]
        new = trial[:N_LIST]
        old = [r["pmid"] for r in csv.DictReader(open(rp.OUT / f"top{N_LIST}_{name}.csv"))]
        out[name] = {"kept_p>=0.5": len(kept), "kept_linked": len(kept) - len(miss), "with_trial_words": len(trial),
                     "studies_kept": len(set().union(*(studies.get(q, set()) for q in kept))),
                     "list_p_min": round(p[new[-1]], 4), "same_as_hyde_list": len(set(new) & set(old)),
                     "left": [q for q in old if q not in new], "entered": [q for q in new if q not in old]}
        with open(OUT / f"top{N_LIST}_{name}.csv", "w", newline="") as f:
            w = csv.writer(f)
            w.writerow(["rank", "pmid", "p", "title_dense_rank", "hyde_dense_rank", "rank_in_hyde_list", "title"])
            for i, q in enumerate(new, 1):
                w.writerow([i, q, round(p[q], 4), trank[q], hrank.get(q, ""),
                            old.index(q) + 1 if q in old else "", text[q]["title"]])
        with open(OUT / f"left_{name}.csv", "w", newline="") as f:
            w = csv.writer(f)
            w.writerow(["rank_in_hyde_list", "pmid", "p", "title_dense_rank", "in_title_pool", "title"])
            for q in out[name]["left"]:
                w.writerow([old.index(q) + 1, q, round(p[q], 4), trank.get(q, ""), int(q in set(pool)),
                            text[q]["title"]])
    a, b = (set(r["pmid"] for r in csv.DictReader(open(OUT / f"top{N_LIST}_{n}.csv"))) for n in MODELS)
    oa, ob = (set(r["pmid"] for r in csv.DictReader(open(rp.OUT / f"top{N_LIST}_{n}.csv"))) for n in MODELS)
    out["union_title_lists"] = len(a | b)
    out["union_title_lists_not_in_hyde_union"] = len((a | b) - (oa | ob))
    (OUT / "summary.json").write_text(json.dumps(out, indent=2))
    print(json.dumps(out, indent=2))


if __name__ == "__main__":
    {"rows": cmd_rows, "report": cmd_report}[sys.argv[1]]()
