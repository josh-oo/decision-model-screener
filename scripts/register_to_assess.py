"""Lists for the two experts of the register rerun (FINDINGS 74). Both new top-30 lists are covered
(results/register_picojev/top30_PicoJev-{0.8B,9B}.csv, union 50); the columns rank_/p_ say which list a record is in,
so a list for one model can be cut from the files. The first expert judged the 30 pilot records
(results/register_picojev/pilot30_decisions.csv, the export of the experts' screening page, pasted by the user
2026-12-14); the second expert has judged nothing. Bibliographic data and abstract from the local PubMed baseline.

Order: best rank in either list, ties by PMID. Writes
  runs/register_picojev/reviewer1_to_assess.{csv,json}   the 34 records not judged yet, then the 6 the first expert
                                                         left undecided ("dubbio"), with the note written then
  runs/register_picojev/reviewer2_to_assess.{csv,json}   all 50 records, without the first expert's decisions
  results/register_picojev/judged_in_new_lists.csv       the pilot records that are in a new list, with the first
                                                         expert's decision
  runs/register_picojev/expert{1,2}_assessment.csv       the files that are sent to the experts: the same records
                                                         with empty columns to fill in (decision: include /
                                                         exclude / unclear by title and abstract; note;
                                                         decision_after_full_text for the unclear ones;
                                                         study_already_in_register for the includes: no = new
                                                         study, yes = further report of a study it holds) and
                                                         without the models' ranks and scores. The records of the
                                                         FIRST model's list come first, so an expert with little
                                                         time judges only these rows and one model is complete
                                                         (UTF-8 with BOM, so that Excel reads the characters);
                                                         the first expert's file has only the 34 records he did
                                                         not judge in the pilot (not the 6 dubbio, 2026-12-16)
The reviewer lists hold abstracts and are not committed (runs/); the .json files have the record format of the experts' screening page (n, pmid, year, p, title, abstract, doi, pmc,
journal, authors).

  .venv/bin/python scripts/register_to_assess.py
"""
import csv, glob, gzip, json, sys
import xml.etree.ElementTree as ET
from multiprocessing import Pool
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "src"), str(ROOT / "scripts")]
import expansion_dense as xd  # noqa: E402
import gepa_pubmed_search as g  # noqa: E402

OUT = ROOT / "results" / "register_picojev"
LISTS = ROOT / "runs" / "register_picojev"       # lists with abstracts: not committed
MODELS = ["PicoJev-0.8B", "PicoJev-9B"]
FIRST = "PicoJev-0.8B"                           # its 30 records are the first rows of the experts' files


def text(el):
    return "".join(el.itertext()).strip() if el is not None else ""


def parse(job):
    name, wanted = job
    out = {}
    for art in ET.fromstring(gzip.open(g.SRC / name).read()):
        pmid = art.findtext("MedlineCitation/PMID")
        if pmid not in wanted:
            continue
        a = art.find("MedlineCitation/Article")
        parts = []
        for x in a.findall("Abstract/AbstractText"):
            parts.append(f"{x.get('Label')}: {text(x)}" if x.get("Label") else text(x))
        date = a.find("Journal/JournalIssue/PubDate")
        year = date.findtext("Year") or (date.findtext("MedlineDate") or "")[:4]
        au = [f"{x.findtext('LastName')} {x.findtext('Initials') or ''}".strip() if x.findtext("LastName")
              else x.findtext("CollectiveName") or "" for x in a.findall("AuthorList/Author")]
        ids = {x.get("IdType"): x.text for x in art.findall("PubmedData/ArticleIdList/ArticleId")}
        out[pmid] = {"year": year, "title": text(a.find("ArticleTitle")),
                     "abstract": "\n\n".join(p for p in parts if p), "doi": ids.get("doi", ""),
                     "pmc": ids.get("pmc", ""), "journal": a.findtext("Journal/ISOAbbreviation") or "",
                     "authors": ", ".join(au[:6]) + (" et al." if len(au) > 6 else "")}
    return out


def main():
    lists = {m: list(csv.DictReader(open(OUT / f"top30_{m}.csv"))) for m in MODELS}
    judged = {r["pmid"]: r for r in csv.DictReader(open(OUT / "pilot30_decisions.csv"))}
    assert len(judged) == 30 and all(r["decision"] for r in judged.values())
    info = {}                                    # pmid -> {model: (rank, p)}
    for m, rows in lists.items():
        for r in rows:
            info.setdefault(r["pmid"], {})[m] = (int(r["rank"]), float(r["p"]))
    order = sorted(info, key=lambda q: (min(r for r, _ in info[q].values()), int(q)))
    new = [q for q in order if q not in judged]

    want = set(order)
    jobs = []
    for f in sorted(glob.glob(str(xd.EMB / "pubmed26n*.npz"))):
        hit = {str(p) for p in np.load(f)["pmid"] if str(p) in want}
        if hit:
            jobs.append((Path(f).name.replace(".npz", ".xml.gz"), hit))
    meta = {}
    with Pool(16) as pool:
        for d in pool.imap_unordered(parse, jobs):
            meta.update(d)
    assert want == set(meta), want - set(meta)
    texts = json.loads((LISTS / "texts.json").read_text())
    for q in order:                              # the title the models scored is the one the experts read
        assert meta[q]["title"] == texts[q]["title"], q

    def cells(q):
        return [x for m in MODELS for x in info[q].get(m, ("", ""))]

    head = [x for m in MODELS for x in (f"rank_{m}", f"p_{m}")]
    FIELDS = ("title", "journal", "authors", "doi", "pmc", "abstract")

    def write(name, pmids, earlier):
        """earlier: add the first expert's undecided judgment (status, note) to the rows."""
        extra = ["status", "note_last_screening"] if earlier else []
        page = []
        with open(LISTS / f"{name}.csv", "w", newline="") as f:
            w = csv.writer(f)
            w.writerow(["n", "pmid", "year"] + head + extra + list(FIELDS))
            for i, q in enumerate(pmids, 1):
                x = meta[q]
                e = [judged[q]["decision"] if q in judged else "new", judged[q]["note"] if q in judged else ""]
                w.writerow([i, q, x["year"]] + cells(q) + (e if earlier else []) + [x[k] for k in FIELDS])
                p = " · ".join(f"{info[q][m][1]:.3f} ({m[8:]}, #{info[q][m][0]})" for m in MODELS if m in info[q])
                page.append({"n": i, "pmid": q, "year": x["year"], "p": p, **{k: x[k] for k in
                             ("title", "abstract", "doi", "pmc", "journal", "authors")}})
                if earlier and q in judged:
                    page[-1].update(last_decision=e[0], last_note=e[1])
        (LISTS / f"{name}.json").write_text(json.dumps(page, ensure_ascii=False, indent=1))

    def write_expert(name, pmids, earlier):
        """The file an expert fills in. earlier: add the note the first expert wrote for the records left undecided."""
        pmids = [q for q in pmids if FIRST in info[q]] + [q for q in pmids if FIRST not in info[q]]
        k = sum(FIRST in info[q] for q in pmids)
        print(f"{name}: rows 1-{k} {FIRST} list ({sum(q in judged for q in pmids[:k]) if earlier else 0} with an "
              f"earlier note), rows {k + 1}-{len(pmids)} only in the other list")
        with open(LISTS / f"{name}.csv", "w", newline="", encoding="utf-8-sig") as f:
            w = csv.writer(f)
            w.writerow(["n", "decision", "note", "decision_after_full_text", "study_already_in_register"]
                       + (["earlier_note"] if earlier else [])
                       + ["title", "abstract", "year", "journal", "authors", "pmid", "doi", "pubmed_link"])
            for i, q in enumerate(pmids, 1):
                x = meta[q]
                e = [f"undecided on {judged[q]['updated'][:10]}: {judged[q]['note']}" if q in judged else ""]
                w.writerow([i, "", "", "", ""] + (e if earlier else [])
                           + [x["title"], x["abstract"] or "(no abstract in PubMed)", x["year"], x["journal"],
                              x["authors"], q, x["doi"], f"https://pubmed.ncbi.nlm.nih.gov/{q}/"])

    open_ = [q for q in order if q in judged and judged[q]["decision"] == "dubbio"]
    write("reviewer1_to_assess", new + open_, True)
    write("reviewer2_to_assess", order, False)
    write_expert("expert1_assessment", new, False)   # only records not judged in the pilot (user, 2026-12-16)
    write_expert("expert2_assessment", order, False)
    with open(OUT / "judged_in_new_lists.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["pilot_rank", "pmid"] + head + ["decision", "note", "title"])
        for q in order:
            if q in judged:
                j = judged[q]
                w.writerow([j["rank"], q] + cells(q) + [j["decision"], j["note"], j["title"]])

    old = [q for q in order if q in judged]
    print(f"union of the new lists {len(order)}; judged in the pilot {len(old)}; to assess {len(new)}")
    for m in MODELS:
        d = [judged[q]["decision"] if q in judged else "new" for q in order if m in info[q]]
        print(m, {k: d.count(k) for k in ("new", "include", "exclude", "dubbio")})
    d = [judged[q]["decision"] for q in old]
    print("union", {k: d.count(k) for k in ("include", "exclude", "dubbio")})
    print(f"reviewer 1: {len(new)} new + {len(open_)} dubbio; reviewer 2: {len(order)}")
    for m in MODELS:
        print(m, "reviewer 2:", sum(m in info[q] for q in order))
    print("without abstract:", [q for q in order if not meta[q]["abstract"]])


if __name__ == "__main__":
    main()
