"""Record titles and abstracts from PubMed (NCBI E-utilities), cached on disk."""
import json
import time
import xml.etree.ElementTree as ET

import requests

from . import DATA

CACHE = DATA / "raw" / "pubmed.jsonl"


def parse(xml: bytes) -> dict:
    found = {}
    for art in ET.fromstring(xml):
        pmid = art.findtext(".//PMID")
        title = art.find(".//ArticleTitle")
        if title is None:
            title = art.find(".//BookTitle")
        parts = []
        for a in art.findall(".//Abstract/AbstractText"):
            text = "".join(a.itertext()).strip()
            parts.append(f"{a.get('Label')}: {text}" if a.get("Label") else text)
        found[pmid] = {"pmid": pmid,
                       "title": "".join(title.itertext()).strip() if title is not None else "",
                       "abstract": "\n".join(p for p in parts if p)}
    return found


def fetch(pmids, batch: int = 200) -> dict:
    """{pmid: {"title", "abstract"}}. PMIDs PubMed no longer returns are kept with empty text."""
    CACHE.parent.mkdir(parents=True, exist_ok=True)
    have = {r["pmid"]: r for r in map(json.loads, CACHE.open())} if CACHE.exists() else {}
    todo = [p for p in pmids if p not in have]
    with CACHE.open("a") as f:
        for i in range(0, len(todo), batch):
            chunk = todo[i:i + batch]
            for attempt in range(5):
                try:
                    r = requests.post("https://eutils.ncbi.nlm.nih.gov/entrez/eutils/efetch.fcgi",
                                      data={"db": "pubmed", "id": ",".join(chunk), "retmode": "xml"}, timeout=120)
                    if r.ok:
                        break
                except requests.RequestException:
                    if attempt == 4:
                        raise
                time.sleep(2 * (attempt + 1))
            r.raise_for_status()
            found = parse(r.content)
            for p in chunk:
                have[p] = found.get(p, {"pmid": p, "title": "", "abstract": "", "missing": True})
                f.write(json.dumps(have[p]) + "\n")
            time.sleep(0.4)
    return have
