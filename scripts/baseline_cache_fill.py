"""Fill the PubMed caches from the local PubMed baseline instead of E-utilities (stage-1 rebuild, user 2026-11-26:
"B", download only what the baseline lacks).

  .venv/bin/python scripts/baseline_cache_fill.py PMIDS.json [--check 3000] [--workers 32]

One pass over data/raw/pubmed_baseline/pubmed26n*.xml.gz (later files override earlier ones, as in
scripts/pubmed_baseline_extract.py). For each wanted PMID it writes rows in the format of the caches that
scripts/cochrane_negatives.py and the release code read, appending only PMIDs a cache does not have yet:
  data/raw/pubmed_summary.jsonl  {pmid, entrez, sortpubdate, pubtype, doi, title, journal, missing}  (= esummary)
  data/raw/pubmed_authors.jsonl  {pmid, authors: ["Surname Initials", ...]}                         (= esummary)
  data/raw/pubmed.jsonl          {pmid, title, abstract}                                              (= efetch parse)
PMIDs not in the baseline (records added after it) are not written: the pipeline then fetches them from NCBI.
--check N: also extracts N PMIDs that are already in all three caches (fetched from NCBI earlier) and reports how
often each field differs, before anything is appended.
"""
import argparse, gzip, json, random, sys
import xml.etree.ElementTree as ET
from multiprocessing import Pool
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "data" / "raw" / "pubmed_baseline"
RAW = ROOT / "data" / "raw"
CACHES = {"summary": RAW / "pubmed_summary.jsonl", "authors": RAW / "pubmed_authors.jsonl", "text": RAW / "pubmed.jsonl"}
MONTHS = {m: i for i, m in enumerate("Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split(), 1)}
WANT = set()


def init(path):
    global WANT
    WANT = set(json.load(open(path)))


def ymd(el, day=True):
    if el is None:
        return None
    y = el.findtext("Year")
    if not y:
        return None
    m = el.findtext("Month") or "1"
    m = MONTHS.get(m[:3], None) or (int(m) if m.isdigit() else 1)
    d = el.findtext("Day") or "1"
    return f"{y}/{m:02d}/{int(d) if d.isdigit() else 1:02d}"


def rows(el):
    pmid = el.findtext(".//PMID")
    title = el.find(".//ArticleTitle")
    if title is None:
        title = el.find(".//BookTitle")
    title = "".join(title.itertext()).strip() if title is not None else ""
    parts = []
    for a in el.findall(".//Abstract/AbstractText"):
        text = "".join(a.itertext()).strip()
        parts.append(f"{a.get('Label')}: {text}" if a.get("Label") else text)
    hist = {d.get("PubStatus"): ymd(d) for d in el.findall(".//PubmedData/History/PubMedPubDate")}
    doi = next((a.text for a in el.findall(".//PubmedData/ArticleIdList/ArticleId") if a.get("IdType") == "doi"), None)
    authors = []
    for al in el.findall(".//AuthorList"):
        if al.get("Type") == "editors":
            continue
        for a in al.findall("Author"):
            if a.findtext("LastName"):
                authors.append(f"{a.findtext('LastName')} {a.findtext('Initials') or ''}".strip())
    summary = {"pmid": pmid, "entrez": hist.get("entrez") or hist.get("pubmed"),
               "sortpubdate": ymd(el.find(".//Journal/JournalIssue/PubDate")),
               "pubtype": [p.text for p in el.findall(".//PublicationTypeList/PublicationType")], "doi": doi,
               "title": title, "journal": el.findtext(".//MedlineJournalInfo/MedlineTA"), "missing": False}
    return {"summary": summary, "authors": {"pmid": pmid, "authors": authors},
            "text": {"pmid": pmid, "title": title, "abstract": "\n".join(p for p in parts if p)}}


def scan(path):
    found = {}
    for _, el in ET.iterparse(gzip.open(path)):
        if el.tag not in ("PubmedArticle", "PubmedBookArticle"):
            continue
        if el.findtext(".//PMID") in WANT:
            r = rows(el)
            found[r["text"]["pmid"]] = r
        el.clear()
    return path.name, found


def cached_ids(path):
    out = set()
    for line in path.open():
        i = line.find('"pmid": "')
        if i >= 0:
            out.add(line[i + 9:line.index('"', i + 9)])
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("pmids"); ap.add_argument("--check", type=int, default=0); ap.add_argument("--workers", type=int, default=32)
    ap.add_argument("--dry", action="store_true", help="extract and check only, append nothing")
    a = ap.parse_args()
    want = set(json.load(open(a.pmids)))
    have = {k: cached_ids(p) for k, p in CACHES.items()}
    check, check_of = [], {}
    if a.check:  # a.check PMIDs per cache, each compared only on that cache's fields
        for k in CACHES:
            pool = sorted(have[k] - want)
            for q in random.Random(0).sample(pool, min(a.check, len(pool))):
                check_of.setdefault(q, set()).add(k)
        check = sorted(check_of)
    tmp = Path(a.pmids).with_suffix(".want.json")
    json.dump(sorted(want | set(check)), open(tmp, "w"))
    files = sorted(SRC.glob("pubmed26n*.xml.gz"))
    out = {}
    with Pool(a.workers, initializer=init, initargs=(str(tmp),)) as pool:
        for i, (name, found) in enumerate(pool.imap(scan, files)):  # file order: later files win
            out.update(found)
            if i % 200 == 0:
                print(f"{i}/{len(files)} files, {len(out):,} found", flush=True)
    print(f"baseline: {sum(p in out for p in want):,} of {len(want):,} wanted PMIDs found", flush=True)

    if check:
        ref = {k: {} for k in CACHES}
        cs = set(check)
        for k, p in CACHES.items():
            for line in p.open():
                i = line.find('"pmid": "')
                pid = line[i + 9:line.index('"', i + 9)] if i >= 0 else None
                if pid in cs:
                    try:
                        ref[k][pid] = json.loads(line)
                    except json.JSONDecodeError:
                        pass
        diff, n = {}, 0
        norm = lambda v: sorted(v) if isinstance(v, list) else v
        for pid in check:
            if pid not in out:
                continue
            n += 1
            for k in check_of[pid]:
                r, b = ref[k].get(pid, {}), out[pid][k]
                for f in b:
                    if f == "pmid" or f not in r:
                        continue
                    same = norm(r[f]) == norm(b[f])
                    if f == "authors":  # esummary "Surname I" vs baseline initials: compare surnames
                        same = [x.split()[0] for x in r[f]] == [x.split()[0] for x in b[f]]
                    if f == "title" and r[f] and b[f]:
                        same = r[f].strip().rstrip(".").lower() == b[f].strip().rstrip(".").lower()
                    diff.setdefault(f"{k}.{f}", [0, []])
                    if not same:
                        diff[f"{k}.{f}"][0] += 1
                        if len(diff[f"{k}.{f}"][1]) < 3:
                            diff[f"{k}.{f}"][1].append((pid, r[f], b[f]))
        print(f"check on {n} PMIDs already cached from NCBI, up to {a.check} per cache (field: differing):")
        for f, (c, ex) in sorted(diff.items()):
            print(f"  {f}: {c} ({c / max(1, n):.1%})" + (f"  e.g. {ex}" if ex else ""))

    if a.dry:
        return
    for k, p in CACHES.items():
        new = [out[q][k] for q in sorted(want) if q in out and q not in have[k]]
        with p.open("a") as f:
            for r in new:
                f.write(json.dumps(r) + "\n")
        print(f"{p.name}: appended {len(new):,}", flush=True)


if __name__ == "__main__":
    main()
