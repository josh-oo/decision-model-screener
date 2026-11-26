"""Leakage check for the other CLEF TAR 2019 Task 2 test review types (DTA 8, Qualitative 2, Prognosis 1), the held-out
generalisation test decided on 2026-11-25 (paper/NOTES.md, Decisions). Same rules as guard D10, applied to every
training source of our models:

  .venv/bin/python scripts/leakage_clef2019_other.py

Test side: the 11 topics in data/raw/clef_tar_repo/2019-TAR/Task2/Testing/{DTA,Qualitative,Prognosis} (sparse
clone of github.com/CLEF-TAR/tar), all records of the abstract-level qrels, any label. Record titles come from the
E-utilities cache (data/raw/pubmed.jsonl), else from the local PubMed baseline XML (no network), parsed with the same
screening.parse_pubmed_xml. Written to data/processed/clef2019_other/{reviews,records}.jsonl, so scoring can reuse
them (PMIDs found in neither are kept with an empty title and counted).

Training sources checked:
  - cochrane    stage 1: data/processed/cochrane/train_neg1 (the rows trained on)
  - dta2018     stage 2: the 36 CLEF TAR 2018 Task 2 training topics used (config.json "topics_used"); papers = the
                trained rows (train.meta.jsonl); review share also against each topic's full qrels pool
  - synergy     SYNERGY+ train split (no longer trained on since 2026-11-24, but in older models such as the
                9B step-423 teacher)
  - tar2019     the 17 val + 20 Intervention test reviews (not training; reported for information)
Rules (D10): (1) same review id or same normalized review title; (2) a source review covering more than 20% of a test
review's records; (3) papers (PMID, DOI or normalized title >= 30 chars, paper_keys from build_requests.py) shared
with any source record, any label, counted per test review and test label.
Output: results/leakage_clef2019_other/report.json and shared_papers.tsv; summary printed.
"""
import collections, glob, gzip, json, re, sys
from multiprocessing import Pool
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src")); sys.path.insert(0, str(ROOT / "scripts"))
from screening import parse_pubmed_xml  # noqa: E402
from build_requests import norm_title, paper_keys  # noqa: E402

TAR = ROOT / "data" / "raw" / "clef_tar_repo"
T19 = TAR / "2019-TAR" / "Task2" / "Testing"
T18 = TAR / "2018-TAR" / "Task2" / "Training"
BASE = ROOT / "data" / "raw" / "pubmed_baseline"
EMB = ROOT / "data" / "processed" / "pubmed_medcpt"
DTA_DIR = ROOT / "data" / "processed" / "onejev" / ("review-criteria__record-title+abstract__label-abstract_else_final"
                                                     "__train-neg1__plus-cochrane-train_neg1__slot__clefdta2018train")
OUT_DATA = ROOT / "data" / "processed" / "clef2019_other"
OUT = ROOT / "results" / "leakage_clef2019_other"
MAX_SHARE = 0.2
TYPES = {"DTA": "dta", "Qualitative": "qualitative", "Prognosis": "prognosis"}


def read(path):
    with open(path) as f:
        return [json.loads(line) for line in f]


def topic_title(path):
    m = re.search(r"^Title:\s*(.+?)\s*$", Path(path).read_text(), re.M)
    return m.group(1) if m else ""


def qrels(path):
    out = collections.defaultdict(dict)
    for line in open(path):
        t, _, p, y = line.split()
        out[t][p] = int(y)
    return out


def parse(job):
    name, wanted = job
    found = parse_pubmed_xml(gzip.open(BASE / name).read())
    return {p: found[p] for p in wanted if p in found}


def test_side():
    reviews, recs = [], []
    for d, typ in TYPES.items():
        abs_q = qrels(next((T19 / d / "qrels").glob("*.abs.2019.qrels")))
        con_q = qrels(next((T19 / d / "qrels").glob("*.content.2019.qrels")))
        for t in sorted(abs_q):
            reviews.append({"review_id": t, "source": "tar2019", "type": typ, "split": "test",
                            "title": topic_title(T19 / d / "topics" / t)})
            for p, y in abs_q[t].items():
                recs.append({"review_id": t, "record_id": f"pmid:{p}", "pmid": p, "doi": None,
                             "label_abstract": y, "label_content": con_q[t].get(p, 0)})
    want = {r["pmid"] for r in recs}
    text = {r["pmid"]: r for r in map(json.loads, open(ROOT / "data" / "raw" / "pubmed.jsonl")) if r["pmid"] in want}
    todo = {int(p) for p in want - set(text)}
    jobs = {}
    for f in sorted(glob.glob(str(EMB / "pubmed26n*.npz"))):
        hit = [str(p) for p in np.load(f)["pmid"] if int(p) in todo]
        if hit:
            jobs[Path(f).name.replace(".npz", ".xml.gz")] = hit
    print(f"{len(want)} test PMIDs: {len(text)} in the E-utilities cache, {len(todo)} looked up in "
          f"{len(jobs)} baseline files", flush=True)
    with Pool(16) as pool:
        for d in pool.imap_unordered(parse, jobs.items()):
            for p, r in d.items():
                text[p] = dict(r, text_source="baseline")
    n_missing = 0
    for r in recs:
        t = text.get(r["pmid"])
        n_missing += t is None
        r.update(title=(t or {}).get("title", ""), abstract=(t or {}).get("abstract", ""), missing=t is None,
                 text_source=(t or {}).get("text_source", "eutils") if t else None)
    OUT_DATA.mkdir(parents=True, exist_ok=True)
    for name, rows in (("reviews", reviews), ("records", recs)):
        with open(OUT_DATA / f"{name}.jsonl", "w") as f:
            for r in rows:
                f.write(json.dumps(r, ensure_ascii=False) + "\n")
    return reviews, recs, n_missing


def train_sources():
    """{source: (reviews {id: title}, papers {review_id: [(keys, label)]}, pool {review_id: set(pmid)} or None)}"""
    src = {}
    # Stage 1: Cochrane
    rv = {r["review_id"]: r["title"] for r in read(ROOT / "data/processed/cochrane/train_neg1/reviews.jsonl")}
    papers = collections.defaultdict(list)
    for r in map(json.loads, open(ROOT / "data/processed/cochrane/train_neg1/records.jsonl")):
        papers[r["review_id"]].append((paper_keys(r), r["label_final"]))
    src["cochrane"] = (rv, papers, None)
    # Stage 2: CLEF 2018 DTA training topics actually used
    used = json.loads((DTA_DIR / "config.json").read_text())["adaptation_set"]["topics_used"]
    rv = {t: topic_title(T18 / "topics" / t) for t in used}
    meta = read(DTA_DIR / "train.meta.jsonl")
    want = {m["record_id"].split(":", 1)[1] for m in meta}
    titles = {r["pmid"]: r["title"] for r in map(json.loads, open(ROOT / "data/raw/pubmed.jsonl")) if r["pmid"] in want}
    q18 = qrels(T18 / "qrels" / "full.train.abs.2018.qrels")
    papers = collections.defaultdict(list)
    for m in meta:
        p = m["record_id"].split(":", 1)[1]
        papers[m["review_id"]].append((paper_keys({"pmid": p, "doi": None, "title": titles.get(p, "")}),
                                       q18[m["review_id"]][p]))
    src["dta2018"] = (rv, papers, {t: set(q18[t]) for t in used})
    # SYNERGY+ train split; CLEF 2019 val/test (information)
    tr = read(ROOT / "data/processed/training/reviews.jsonl")
    for name, keep in (("synergy", lambda r: r["source"] == "synergy" and r["split"] == "train"),
                       ("tar2019", lambda r: r["source"] == "tar2019")):
        rv = {r["review_id"]: r["title"] for r in tr if keep(r)}
        papers = collections.defaultdict(list)
        for r in map(json.loads, open(ROOT / "data/processed/training/records.jsonl")):
            if r["review_id"] in rv:
                lab = r["label_final"] if r["label_final"] is not None else r["label_abstract"]
                papers[r["review_id"]].append((paper_keys(r), lab))
        src[name] = (rv, papers, None)
    return src


def main():
    reviews, recs, n_missing = test_side()
    src = train_sources()
    by_review = collections.defaultdict(list)
    for r in recs:
        by_review[r["review_id"]].append(r)
    report = {"test_reviews": len(reviews), "test_records": len(recs), "test_pmids_without_text": n_missing,
              "max_share": MAX_SHARE, "reviews": {}}
    shared_rows = []
    index = {}
    for name, (srv, papers, pool) in src.items():
        all_keys = collections.defaultdict(list)
        for s, plist in papers.items():
            for k, lab in plist:
                for kk in k:
                    all_keys[kk].append((s, lab))
        index[name] = (all_keys, {s: set().union(*(k for k, _ in plist)) for s, plist in papers.items() if plist})
    for rv in reviews:
        t, mine = rv["review_id"], by_review[rv["review_id"]]
        keys = [paper_keys(r) for r in mine]
        out = {"type": rv["type"], "title": rv["title"], "records": len(mine),
               "includes_abs": sum(r["label_abstract"] for r in mine)}
        for name, (srv, papers, pool) in src.items():
            all_keys, review_keys = index[name]
            same_id = t in srv
            same_title = [s for s, ti in srv.items() if norm_title(ti) and norm_title(ti) == norm_title(rv["title"])]
            big = {}
            for s, sk in review_keys.items():
                share = sum(bool(k & sk) for k in keys) / max(1, len(keys))
                if share > MAX_SHARE:
                    big[s] = round(share, 3)
            if pool:
                for s, pm in pool.items():
                    share = sum(r["pmid"] in pm for r in mine) / max(1, len(mine))
                    if share > MAX_SHARE:
                        big[f"{s} (full qrels pool)"] = round(share, 3)
            n_shared = n_shared_inc = n_shared_as_pos = 0
            for r, k in zip(mine, keys):
                matched = {x for kk in k for x in all_keys.get(kk, [])}
                if matched:
                    n_shared += 1
                    n_shared_inc += r["label_abstract"]
                    n_shared_as_pos += any(lab == 1 for _, lab in matched)
                    shared_rows.append((name, t, r["pmid"], r["label_abstract"],
                                        ",".join(sorted({s for s, _ in matched})),
                                        max((lab or 0) for _, lab in matched)))
            hits = {"same_review_id": same_id, "same_review_title": same_title, "source_reviews_over_share": big,
                    "shared_papers": n_shared, "shared_test_includes": n_shared_inc,
                    "shared_papers_positive_in_source": n_shared_as_pos}
            out[name] = hits
        report["reviews"][t] = out
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "report.json").write_text(json.dumps(report, indent=1, ensure_ascii=False) + "\n")
    with open(OUT / "shared_papers.tsv", "w") as f:
        f.write("source\ttest_review\tpmid\ttest_label_abstract\tsource_reviews\tsource_label_max\n")
        for row in shared_rows:
            f.write("\t".join(map(str, row)) + "\n")
    print(f"\n{len(recs)} records, {n_missing} PMIDs without text\n")
    print(f"{'review':10} {'type':12} {'recs':>6} {'inc':>4} | " + " | ".join(f"{n:>22}" for n in src))
    print(" " * 38 + "|" + " | ".join(f"{'review / papers (inc)':>22}" for _ in src))
    for t, o in report["reviews"].items():
        cells = []
        for n in src:
            h = o[n]
            flag = "ID" if h["same_review_id"] else ("TITLE" if h["same_review_title"] else
                                                    (">20%" if h["source_reviews_over_share"] else "-"))
            cells.append(f"{flag:>6} {h['shared_papers']:>7} ({h['shared_test_includes']:>3})")
        print(f"{t:10} {o['type']:12} {o['records']:>6} {o['includes_abs']:>4} | " + " | ".join(f"{c:>22}" for c in cells))
    print(f"\nwrote {OUT / 'report.json'} and shared_papers.tsv")


if __name__ == "__main__":
    main()
