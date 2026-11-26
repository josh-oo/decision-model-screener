"""Titles and abstracts for a PMID list from the local PubMed baseline, in the release cache format.

  .venv/bin/python scripts/pubmed_baseline_extract.py PMIDS.txt OUT.jsonl [--workers 32]

Same text as release/screener/pubmed.parse (E-utilities): title = ArticleTitle (else BookTitle), abstract = the
AbstractText parts, "Label: text" when labelled, joined by newlines. Baseline files are read in order and a later
file overrides an earlier one (updated records). PMIDs not found are not written; pubmed.fetch then asks E-utilities.
Input: data/raw/pubmed_baseline/pubmed26nXXXX.xml.gz (runs/download-pubmed-baseline.sh).
"""
import argparse, gzip, json, sys
import xml.etree.ElementTree as ET
from multiprocessing import Pool
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "data" / "raw" / "pubmed_baseline"
WANT = set()


def init(path):
    global WANT
    WANT = set(Path(path).read_text().split())


def scan(path):
    found = {}
    for _, el in ET.iterparse(gzip.open(path)):
        if el.tag not in ("PubmedArticle", "PubmedBookArticle"):
            continue
        pmid = el.findtext(".//PMID")
        if pmid in WANT:
            title = el.find(".//ArticleTitle")
            if title is None:
                title = el.find(".//BookTitle")
            parts = []
            for a in el.findall(".//Abstract/AbstractText"):
                text = "".join(a.itertext()).strip()
                parts.append(f"{a.get('Label')}: {text}" if a.get("Label") else text)
            found[pmid] = {"pmid": pmid, "title": "".join(title.itertext()).strip() if title is not None else "",
                           "abstract": "\n".join(p for p in parts if p)}
        el.clear()
    return path.name, found


ap = argparse.ArgumentParser()
ap.add_argument("pmids"); ap.add_argument("out"); ap.add_argument("--workers", type=int, default=32)
a = ap.parse_args()
files = sorted(SRC.glob("pubmed26n*.xml.gz"))
want = set(Path(a.pmids).read_text().split())
out = {}
with Pool(a.workers, initializer=init, initargs=(a.pmids,)) as pool:
    for i, (name, found) in enumerate(pool.imap(scan, files)):  # imap keeps file order: later files win
        out.update(found)
        if i % 100 == 0:
            print(f"{i}/{len(files)} files, {len(out):,}/{len(want):,} found", file=sys.stderr, flush=True)
with open(a.out, "w") as f:
    for p in sorted(out):
        f.write(json.dumps(out[p]) + "\n")
print(f"{len(out):,} of {len(want):,} PMIDs found in {len(files)} baseline files", file=sys.stderr)
