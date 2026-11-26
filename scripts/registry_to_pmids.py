#!/usr/bin/env python3
"""Extract PubMed IDs from an export of a review's trial registry, to run on any laptop (Python 3.8+, standard library
only, no install).

  python3 registry_to_pmids.py export.ris                       # only the IDs already in the export
  python3 registry_to_pmids.py export.ris more.csv --resolve    # also look up missing PMIDs by DOI / title at NCBI
  python3 registry_to_pmids.py export.csv --resolve --study-col "Study ID" --api-key <NCBI key>

Input: one or more export files of the registry in any of these formats (detected by content, not by name):
  RIS (.ris, EndNote/Zotero/CRS "RIS" export), PubMed/MEDLINE (.nbib / .txt, "PMID- ..."), BibTeX (.bib),
  EndNote XML or PubMed XML (.xml), CSV/TSV with a header row, JSON (list of objects). Anything else is read as plain
  text, one record per non-empty line. Excel: save as CSV first.
From every record it takes PMIDs (fields PMID/AN/ID, pubmed.ncbi.nlm.nih.gov/<id> links, "PMID: <id>"), DOIs, the title
and trial-registry IDs (NCT, ISRCTN, EudraCT, ACTRN, ChiCTR, CTRI, DRKS, IRCT, JPRN/UMIN, NTR/NL, ...).

--resolve: for records without a PMID, asks NCBI E-utilities (esearch) by DOI, then by exact title, and keeps a PMID
only if it is the single hit and its PubMed title matches the record's title. Only DOIs and titles are sent to NCBI.
Answers are cached in registry_pmids.cache.json next to the output, so an interrupted run resumes. NCBI allows 3
requests/s without an API key and 10 with one (free: https://www.ncbi.nlm.nih.gov/account/ -> API key).

Output (upload this file): registry_pmids.csv, one row per record:
  entry, source_file, study_id, title, doi, pmid, pmid_source (export | doi | title | ""), registry_ids, n_pmids
and a summary on screen. Records with several PMIDs keep them all, separated by ";".
"""
import argparse, csv, json, re, sys, time, urllib.parse, urllib.request
from pathlib import Path

PMID_PATTERNS = [
    r"pubmed(?:\.ncbi\.nlm\.nih\.gov)?/(?:pubmed/)?(\d{1,9})\b",
    r"ncbi\.nlm\.nih\.gov/pubmed/(\d{1,9})\b",
    r"\bPMID\s*[:=\-]?\s*(\d{1,9})\b",
    r"\bPubMed\s*ID\s*[:=\-]?\s*(\d{1,9})\b",
]
DOI_RE = re.compile(r"\b(10\.\d{4,9}/[^\s\"'<>{}]+)", re.I)
REGISTRY_RE = re.compile(
    r"\b(NCT\d{8}|ISRCTN\d{8}|\d{4}-\d{6}-\d{2}|ACTRN\d{14}|ChiCTR[-\w]{6,20}|CTRI/\d{4}/\d{2,3}/\d{6}|DRKS\d{8}"
    r"|IRCT\d{6,}N?\d*|UMIN\d{9}|JPRN-\w+|NTR\d{3,5}|NL\d{3,5}|NL-OMON\d+|KCT\d{7}|PACTR\d{15}|TCTR\d{11}"
    r"|SLCTR/\d{4}/\d{3}|RBR-\w+|EUCTR[\d-]+)\b", re.I)
EUTILS = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/"
STOPWORDS = set("""about above after again against also among another anyway been before being below between both but
could does doing down during each either enough from further given have having here however into itself just made
mainly make many might more most mostly much must nearly neither nevertheless obtained often other our overall
perhaps quite rather really regarding seem seen several should show showed shown shows significantly since some such
than that their theirs them then there therefore these they this those through thus together under unless upon used
using various very what when where whether which while with within without would""".split())


def norm_title(t):
    return re.sub(r"[^a-z0-9]+", " ", (t or "").lower()).strip()


def clean_doi(d):
    d = re.sub(r"^https?://(dx\.)?doi\.org/", "", d.strip(), flags=re.I)
    return d.rstrip(".,;)]").lower()


# ---------- parsing: every parser yields dicts with keys title, text (all of the record), study_id ----------

def parse_ris(text):
    rec, title, sid = [], "", ""
    for line in text.splitlines():
        m = re.match(r"^([A-Z][A-Z0-9])  -\s?(.*)$", line)
        if m and m.group(1) == "ER":
            yield {"title": title, "text": "\n".join(rec), "study_id": sid}
            rec, title, sid = [], "", ""
            continue
        rec.append(line)
        if m and m.group(1) in ("TI", "T1") and not title:
            title = m.group(2).strip()
        if m and m.group(1) == "ID" and not sid:
            sid = m.group(2).strip()
    if rec and any(l.strip() for l in rec):
        yield {"title": title, "text": "\n".join(rec), "study_id": sid}


def parse_medline(text):
    for block in re.split(r"\n\s*\n(?=PMID-)", text):
        if not block.strip():
            continue
        m = re.search(r"^TI  - (.+(?:\n      .+)*)", block, re.M)
        title = " ".join(m.group(1).split()) if m else ""
        yield {"title": title, "text": block, "study_id": ""}


def parse_bibtex(text):
    for m in re.finditer(r"@\w+\s*\{\s*([^,]*),(.*?)\n\}", text, re.S):
        t = re.search(r"\btitle\s*=\s*[{\"](.+?)[}\"]\s*,?\s*\n", m.group(2), re.S | re.I)
        yield {"title": re.sub(r"[{}]", "", " ".join(t.group(1).split())) if t else "", "text": m.group(0),
               "study_id": m.group(1).strip()}


def parse_xml(text):
    tag = "PubmedArticle" if "<PubmedArticle" in text else "record"
    for m in re.finditer(rf"<{tag}\b.*?</{tag}>", text, re.S):
        block = m.group(0)
        t = re.search(r"<(?:ArticleTitle|title)\b[^>]*>(.*?)</(?:ArticleTitle|title)>", block, re.S)
        title = " ".join(re.sub(r"<[^>]+>", "", t.group(1)).split()) if t else ""
        own = block.split("<ReferenceList", 1)[0]          # PubMed XML: not the cited works
        yield {"title": title, "text": own, "study_id": ""}


def parse_table(text, delimiter, study_col):
    rows = csv.DictReader(text.splitlines(), delimiter=delimiter)
    tcol = next((c for c in rows.fieldnames or [] if c and c.strip().lower() in ("title", "ti", "article title",
                                                                                 "primary title")), None)
    for row in rows:
        yield {"title": (row.get(tcol) or "").strip() if tcol else "",
               "text": "\n".join(f"{k}: {v}" for k, v in row.items() if v),
               "study_id": (row.get(study_col) or "").strip() if study_col else ""}


def parse_json(text):
    data = json.loads(text)
    if isinstance(data, dict):
        data = next((v for v in data.values() if isinstance(v, list)), [data])
    for obj in data:
        flat = json.dumps(obj, ensure_ascii=False)
        title = obj.get("title", "") if isinstance(obj, dict) else ""
        yield {"title": title if isinstance(title, str) else "", "text": flat, "study_id": ""}


def parse_lines(text):
    for line in text.splitlines():
        if line.strip():
            yield {"title": "", "text": line, "study_id": ""}


def parse_file(path, study_col):
    raw = Path(path).read_bytes()
    text = raw.decode("utf-8-sig", errors="replace")
    head = text.lstrip()[:2000]
    if re.search(r"^TY  - ", text, re.M):
        return "RIS", parse_ris(text)
    if re.search(r"^PMID- ", text, re.M):
        return "MEDLINE", parse_medline(text)
    if head.startswith("<") or "<?xml" in head:
        return "XML", parse_xml(text)
    if head.startswith("@"):
        return "BibTeX", parse_bibtex(text)
    if head.startswith("[") or head.startswith("{"):
        try:
            return "JSON", list(parse_json(text))
        except ValueError:
            pass
    first = text.splitlines()[0] if text else ""
    if first.count("\t") >= 1:
        return "TSV", parse_table(text, "\t", study_col)
    if first.count(",") >= 1 or first.count(";") >= 1:
        delim = ";" if first.count(";") > first.count(",") else ","
        return "CSV", parse_table(text, delim, study_col)
    return "lines", parse_lines(text)


def extract(rec):
    text = rec["text"]
    pmids = set()
    for pat in PMID_PATTERNS:
        pmids.update(re.findall(pat, text, re.I))
    for line in text.splitlines():                       # RIS AN / CSV "pmid" column with a bare number
        m = re.match(r"^\s*(?:AN  -|PMID-|(?:pmid|pubmed[ _]?id)\s*[:=])\s*[{\"']?(\d{1,9})[}\"']?\s*,?\s*$", line, re.I)
        if m:
            pmids.add(m.group(1))
    dois = []
    for d in DOI_RE.findall(text):
        d = clean_doi(d)
        if d not in dois:
            dois.append(d)
    regs = sorted({r.upper() for r in REGISTRY_RE.findall(text)})
    return sorted(pmids, key=int), dois, regs


# ---------- NCBI lookup ----------

class Ncbi:
    def __init__(self, cache_path, api_key, email):
        self.cache_path = cache_path
        self.cache = json.loads(cache_path.read_text()) if cache_path.exists() else {}
        self.extra = {"tool": "registry_to_pmids"}
        if api_key:
            self.extra["api_key"] = api_key
        if email:
            self.extra["email"] = email
        self.wait = 0.11 if api_key else 0.35
        self.last = 0.0

    def get(self, endpoint, params):
        key = endpoint + "?" + urllib.parse.urlencode(sorted(params.items()))
        if key in self.cache:
            return self.cache[key]
        for attempt in range(5):
            time.sleep(max(0.0, self.wait - (time.time() - self.last)))
            self.last = time.time()
            try:
                url = EUTILS + endpoint + "?" + urllib.parse.urlencode({**params, **self.extra, "retmode": "json"})
                with urllib.request.urlopen(url, timeout=60) as r:
                    data = json.loads(r.read().decode())
                break
            except Exception as e:  # network hiccup or 429: back off and retry
                print(f"  NCBI retry {attempt + 1}: {e}", file=sys.stderr)
                time.sleep(2 * (attempt + 1))
        else:
            raise RuntimeError(f"NCBI failed for {key}")
        self.cache[key] = data
        if len(self.cache) % 50 == 0:
            self.save()
        return data

    def save(self):
        self.cache_path.write_text(json.dumps(self.cache))

    def search(self, term):
        return self.get("esearch.fcgi", {"db": "pubmed", "term": term, "retmax": "5"})["esearchresult"].get("idlist", [])

    def title_of(self, pmid):
        res = self.get("esummary.fcgi", {"db": "pubmed", "id": pmid}).get("result", {})
        return res.get(pmid, {}).get("title", "")

    def resolve(self, doi_list, title):
        """(pmid, how) or ("", "")."""
        nt = norm_title(title)
        for doi in doi_list:
            ids = self.search(f'"{doi}"[aid]') or self.search(f"{doi}[doi]")
            if len(ids) == 1 and (not nt or similar(nt, norm_title(self.title_of(ids[0])))):
                return ids[0], "doi"
        if len(nt) >= 30:
            # every title word as its own [ti] term (phrase search misses long titles; bare words get expanded)
            words = [w for w in nt.split() if len(w) > 3 and not w.isdigit() and w not in STOPWORDS][:12]
            ids = self.search(" AND ".join(f"{w}[ti]" for w in words))
            same = [p for p in ids if similar(nt, norm_title(self.title_of(p)))]
            if len(same) == 1:
                return same[0], "title"
        return "", ""


def similar(a, b):
    """Same title up to punctuation, a trailing translation note or small edits (word-set overlap >= 0.9)."""
    if not a or not b:
        return False
    if a == b or a in b or b in a:
        return True
    wa, wb = set(a.split()), set(b.split())
    return len(wa & wb) / max(len(wa), len(wb)) >= 0.9


# ---------- main ----------

def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("files", nargs="+", help="registry export file(s)")
    ap.add_argument("-o", "--out", default="registry_pmids.csv")
    ap.add_argument("--resolve", action="store_true", help="look up missing PMIDs by DOI / title at NCBI")
    ap.add_argument("--study-col", help="CSV column with the registry's study ID (keeps reports of one study together)")
    ap.add_argument("--api-key", help="NCBI API key (optional, faster)")
    ap.add_argument("--email", help="contact e-mail for NCBI (optional; NCBI asks for one)")
    args = ap.parse_args()

    rows = []
    for path in args.files:
        fmt, recs = parse_file(path, args.study_col)
        n0 = len(rows)
        for rec in recs:
            pmids, dois, regs = extract(rec)
            rows.append({"source_file": Path(path).name, "study_id": rec["study_id"], "title": rec["title"],
                         "doi": ";".join(dois), "pmid": ";".join(pmids), "pmid_source": "export" if pmids else "",
                         "registry_ids": ";".join(regs)})
        print(f"{path}: read as {fmt}, {len(rows) - n0} records")
    if not rows:
        sys.exit("no records found")

    if args.resolve:
        ncbi = Ncbi(Path(args.out).with_suffix(".cache.json"), args.api_key, args.email)
        todo = [r for r in rows if not r["pmid"] and (r["doi"] or len(norm_title(r["title"])) >= 30)]
        print(f"looking up {len(todo)} records without PMID at NCBI ...")
        for i, r in enumerate(todo, 1):
            pmid, how = ncbi.resolve([d for d in r["doi"].split(";") if d], r["title"])
            r["pmid"], r["pmid_source"] = pmid, how
            if i % 25 == 0:
                print(f"  {i}/{len(todo)}")
        ncbi.save()

    with open(args.out, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["entry", "source_file", "study_id", "title", "doi", "pmid", "pmid_source",
                                          "registry_ids", "n_pmids"])
        w.writeheader()
        for i, r in enumerate(rows, 1):
            w.writerow({"entry": i, **r, "n_pmids": len([p for p in r["pmid"].split(";") if p])})

    with_pmid = sum(1 for r in rows if r["pmid"])
    by = {s: sum(1 for r in rows if r["pmid_source"] == s) for s in ("export", "doi", "title")}
    only_reg = sum(1 for r in rows if not r["pmid"] and r["registry_ids"])
    studies = {r["study_id"] for r in rows if r["study_id"]}
    print(f"\n{len(rows)} records" + (f" in {len(studies)} studies" if studies else ""))
    print(f"  with PMID: {with_pmid} (from export {by['export']}, by DOI {by['doi']}, by title {by['title']})")
    print(f"  without PMID: {len(rows) - with_pmid} (of these {only_reg} have a trial-registry ID)")
    print(f"  unique PMIDs: {len({p for r in rows for p in r['pmid'].split(';') if p})}")
    print(f"wrote {args.out}")


if __name__ == "__main__":
    main()
