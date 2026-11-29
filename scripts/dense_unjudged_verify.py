"""Are the unjudged records matched to the Cochrane reference lists (scripts/dense_unjudged_cochrane.py) true includes?

  .venv/bin/python scripts/dense_unjudged_verify.py

Three checks, no model, no API:
1. Match: first-author surname and publication year of the PubMed record (local baseline XML) vs the Cochrane study
   label ("Zelnik 2015") and the report's author list.
2. Label rule: CLEF labels reports of Cochrane-excluded studies abstract-level include (entry 31, CD005139)? Checked
   on every review: share of Cochrane included / excluded reports in the Boolean set with label_abs = 1.
3. New study or another report of a known one: does the matched study have any report in the Boolean set (by PMID
   or exact normalized title)?
Outputs: results/dense_search/unjudged_verify.csv (one row per matched record), printed summary.
"""
import glob, gzip, json, re, sys, unicodedata
import xml.etree.ElementTree as ET
from multiprocessing import Pool
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "scripts")]
import dense_search as ds  # noqa: E402
from dense_unjudged_cochrane import GROUPS, norm, title_of  # noqa: E402


def fold(s):
    return unicodedata.normalize("NFKD", s or "").encode("ascii", "ignore").decode().lower()


def parse(job):
    name, wanted = job
    out = {}
    root = ET.fromstring(gzip.open(ds.BASELINE / name).read())
    for art in root.iter("PubmedArticle"):
        pm = art.findtext("MedlineCitation/PMID")
        if pm not in wanted:
            continue
        a = art.find("MedlineCitation/Article")
        last = a.findtext("AuthorList/Author/LastName") or a.findtext("AuthorList/Author/CollectiveName") or ""
        yr = a.findtext("Journal/JournalIssue/PubDate/Year") or (a.findtext("Journal/JournalIssue/PubDate/MedlineDate") or "")[:4]
        out[pm] = (last, yr)
    return out


def main():
    m = pd.read_csv(ds.OUT / "unjudged_cochrane.csv", dtype={"pmid": str})
    refs = {}
    for line in open(ROOT / "data/processed/cochrane/references.jsonl"):
        r = json.loads(line)
        refs[r["doi"].split(".")[2]] = r
    # 1. first author and year from the baseline
    want = set(m.pmid)
    jobs = []
    for f in sorted(glob.glob(str(ROOT / "data/processed/pubmed_medcpt/pubmed26n*.npz"))):
        hit = {str(p) for p in np.load(f)["pmid"] if str(p) in want}
        if hit:
            jobs.append((Path(f).name.replace(".npz", ".xml.gz"), hit))
    meta = {}
    with Pool(32) as pool:
        for d in pool.imap_unordered(parse, jobs):
            meta.update(d)  # later baseline files hold newer versions of a record
    rows = []
    rvs = {s: ds.reviews(s) for s in ds.SPLITS}
    btitle = {}
    for s in ds.SPLITS:
        for line in open(ds.BENCH / f"{s}.jsonl"):
            r = json.loads(line)
            rid, rec = r["id"].split("|")
            btitle.setdefault(rid, set()).add(norm(title_of(r)))
    for x in m.itertuples():
        ref, rv = refs[x.review], rvs[x.split][x.review]
        st = next(s for g in GROUPS for s in ref.get(g, []) if s["study"] == x.study)
        label = re.sub(r"\{.*?\}", "", x.study).strip()
        lab_name = fold(re.split(r"[\s,(]", label)[0])
        lab_year = (re.findall(r"(19|20)(\d\d)", label) or [("", "")])[0]
        lab_year = "".join(lab_year)
        rep = next((r for r in st["reports"] if (r.get("pmid") and str(r["pmid"]) == x.pmid)
                    or (r.get("title") and norm(r["title"]) == norm(x.title))), None)
        rep_auth = fold(rep["authors"][0]) if rep and rep.get("authors") else ""
        last, yr = meta.get(x.pmid, ("", ""))
        known = any((r.get("pmid") and str(r["pmid"]) in rv["boolean"]) or
                    (r.get("title") and norm(r["title"]) in btitle.get(x.review, set())) for r in st["reports"])
        rows.append({**x._asdict(), "pubmed_first_author": last, "pubmed_year": yr, "study_label": label,
                     "report_first_author": rep["authors"][0] if rep and rep.get("authors") else "",
                     "author_ok": bool(last) and (fold(last) in rep_auth or fold(last) == lab_name),
                     "year_ok": bool(yr) and lab_year != "" and abs(int(yr) - int(lab_year)) <= 2,
                     "study_in_boolean": known})
    v = pd.DataFrame(rows).drop(columns="Index")
    v.to_csv(ds.OUT / "unjudged_verify.csv", index=False)

    print("1. match check (author: PubMed first author in the report's first author or = study label name;"
          " year within 2 of the study label)")
    print(v.groupby(["split", "match"]).agg(n=("pmid", "size"), author_ok=("author_ok", "sum"),
                                            year_ok=("year_ok", "sum")).to_string())
    bad = v[~v.author_ok]
    print(f"\n   author mismatches ({len(bad)}):")
    print(bad[["review", "pmid", "match", "study_label", "report_first_author", "pubmed_first_author", "pubmed_year",
               "title"]].to_string(index=False, max_colwidth=70))

    print("\n2. CLEF label of Cochrane reports inside the Boolean set (share with label_abs = 1 / label_content = 1)")
    tot = {}
    for s, rv in rvs.items():
        for rid, r in rv.items():
            for g in ("included", "excluded"):
                for st in refs[rid].get(g, []):
                    for rep in st["reports"]:
                        pm = str(rep["pmid"]) if rep.get("pmid") else None
                        if pm and pm in r["boolean"]:
                            t = tot.setdefault((rid, g), [0, 0, 0])
                            t[0] += 1; t[1] += pm in r["abs"]; t[2] += pm in r["content"]
    lab = pd.DataFrame([(rid, g, *t) for (rid, g), t in tot.items()], columns=["review", "group", "n", "abs1", "con1"])
    agg = lab.groupby("group")[["n", "abs1", "con1"]].sum()
    print(agg.assign(abs_share=lambda d: (d.abs1 / d.n).round(3), con_share=lambda d: (d.con1 / d.n).round(3)).to_string())
    low = lab[(lab.abs1 / lab.n) < 0.8]
    print("   reviews with < 80% abs-labelled:\n" + (low.to_string(index=False) if len(low) else "   none"))

    print("\n3. new study or another report of a study already in the Boolean set")
    print(v.groupby(["split", "group", "study_in_boolean"]).agg(n=("pmid", "size"),
          studies=("study", "nunique"), kept_any=("kept_seeds", lambda k: (k > 0).sum())).to_string())


if __name__ == "__main__":
    main()
