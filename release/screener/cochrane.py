"""Cochrane data rebuilt from the shipped ID lists.

We ship no Cochrane text. `labels/` holds only identifiers and labels:

  cochrane_reviews.tsv   stage-1 reviews: review_id, doi (the review version we used), criteria_sha1
  cochrane_records.tsv   stage-1 rows in training order: review_id, pmid, label (1 included study, 0 similar article)
  dta_reviews.tsv        stage-2 criteria: the 71 DTA topics of the CLEF TAR 2019 development set we train on:
                         review_id, doi, criteria_source, pmcid, criteria_sha1. criteria_source "full" = the review's
                         Cochrane Library /full page; "pmc_full" = the same review version on PubMed Central (the
                         Cochrane page shows only the abstract for these 5 reviews)

`build()` downloads each review's /full page from the Cochrane Library (selection criteria) and the records' titles
and abstracts from PubMed, and writes the files `1_data.ipynb` reads:

  data/raw/cochrane/reviews.jsonl     review_id, doi, criteria (the review's criteria sections, see sections())
  data/raw/cochrane/records.jsonl     review_id, record_id, pmid, title, abstract, label_final
  data/raw/cochrane_criteria.jsonl    review, doi, criteria_source, criteria (stage-2 reviews)

The criteria_sha1 columns are hashes of the criteria text we trained on; `build()` reports how many downloaded
criteria differ (a page can change after we downloaded it in November 2026).
"""
import csv
import hashlib
import json
import re
import time
from html.parser import HTMLParser

import requests

from . import DATA, HOME, pubmed
from .prompt import criteria_text

LABELS = HOME / "labels"
PAGES = DATA / "raw" / "cochrane_pages"
PAUSE = 2.0  # seconds between requests to the Cochrane Library

SECTIONS = {"Types of studies": "studies", "Types of participants": "participants",
            "Types of interventions": "interventions", "Types of outcome measures": "outcomes"}
START = re.compile(r"^criteria for considering studies", re.I)
END = re.compile(r"^(search methods for identification of studies|search methods)\b", re.I)
BLOCK = {"p", "div", "li", "h1", "h2", "h3", "h4", "h5", "h6", "section", "br", "tr", "ul", "ol", "title", "sec",
         "list-item", "label"}
HEAD = {"h1", "h2", "h3", "h4", "h5", "h6", "title"}
SKIP = ("script", "style", "nav", "header", "footer")
UI_LINES = {"Open in table viewer"}


def sha1(text: str) -> str:
    return hashlib.sha1(text.encode()).hexdigest()


def tsv(name: str) -> list:
    with open(LABELS / name, newline="") as f:
        return list(csv.DictReader(f, delimiter="\t"))


# ---------------------------------------------------------------- page -> criteria

TABLE_ID = re.compile(r"-tblf?-\d+")   # table wrappers on Cochrane and PMC pages


class TextLines(HTMLParser):
    """HTML to text lines; headings are prefixed with '#' by level.
    Tables are left out (CLEF TAR format, decision 2026-11-26): every element whose id contains "-tbl-" (Cochrane
    `<div class="table" id="CD...-tbl-0001">`, PMC `<section id="CD...-tbl-0001">`) with its caption, cells, footnotes
    and viewer links; the text around it, including a sentence that points to the table, is kept."""
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.lines, self.buf, self.skip, self.head = [], [], 0, None
        self.tbl_tag, self.tbl_depth = None, 0

    def flush(self):
        text = " ".join("".join(self.buf).split())
        if text:
            level = int(self.head[1]) if self.head and self.head[1:].isdigit() else 3
            self.lines.append(("#" * level + " " if self.head else "") + text)
        self.buf = []

    def handle_starttag(self, tag, attrs):
        if tag in SKIP:
            self.skip += 1
        if self.tbl_tag == tag:
            self.tbl_depth += 1
        elif self.tbl_tag is None and TABLE_ID.search(dict(attrs).get("id") or ""):
            self.tbl_tag, self.tbl_depth = tag, 1
            self.skip += 1
        if tag in BLOCK:
            self.flush()
            if tag in HEAD:
                self.head = tag

    def handle_endtag(self, tag):
        if tag in SKIP:
            self.skip = max(0, self.skip - 1)
        if tag == self.tbl_tag:
            self.tbl_depth -= 1
            if self.tbl_depth == 0:
                self.tbl_tag = None
                self.skip = max(0, self.skip - 1)
        if tag in BLOCK:
            self.flush()
            if tag in HEAD:
                self.head = None

    def handle_data(self, data):
        if not self.skip:
            self.buf.append(data)


def lines(html: str) -> list:
    p = TextLines()
    p.feed(html)
    p.flush()
    return [l for l in p.lines if l not in UI_LINES]


def full_criteria(lines: list):
    """Methods section 'Criteria for considering studies for this review' up to 'Search methods', or None."""
    bare = [l.lstrip("# ") for l in lines]
    for s in [i for i, l in enumerate(bare) if START.match(l)]:  # the first match can be a table-of-contents entry
        ends = [i for i in range(s + 1, len(bare)) if END.match(bare[i])]
        if ends and ends[0] - s > 3:
            return "\n".join(lines[s:ends[0]])
    return None


def abstract_criteria(lines: list):
    """'Selection criteria' paragraph of the abstract (the only criteria of a paywalled review), or None."""
    i = next((i for i, l in enumerate(lines) if l == "### Selection criteria"), None)
    if i is None:
        return None
    j = next((j for j in range(i + 1, len(lines)) if lines[j].startswith(("## ", "### "))), len(lines))
    return "\n".join(l for l in lines[i + 1:j] if l != "available in").strip() or None


def sections(criteria: str):
    """Every '#### heading' block of the criteria section, whatever the review type, as {key: text}; deeper headings
    become 'Heading: text'. The four standard intervention headings get short keys (prompt.SECTIONS renders them
    back); any other heading is its own key. Text before the first heading goes under "Criteria", a repeated heading
    is appended. None if there is no text. (Same as scripts/prepare_cochrane_data.py generic_sections.)"""
    blocks, cur = {}, None
    for line in criteria.split("\n"):
        if line.startswith("### "):
            continue
        if line.startswith("#### "):
            cur = line[5:].strip()
            blocks.setdefault(cur, [])
        elif line.startswith("#####"):
            blocks.setdefault(cur or "Criteria", []).append(line.lstrip("#").strip() + ":")
        elif line.strip():
            blocks.setdefault(cur or "Criteria", []).append(line.strip())
    out = {}
    for name, ls in blocks.items():
        text = ""
        for l in ls:  # glue "Heading:" onto the next line
            text += (" " if text.endswith(":") else "\n" if text else "") + l
        if text.strip():
            out[SECTIONS.get(name, name)] = text.strip()
    return out or None


# ---------------------------------------------------------------- download

def page(doi: str, session, retries: int = 4, url: str = None):
    """/full page of one review version (or `url`, the review's PubMed Central page), cached. A page without the
    methods criteria (the Cochrane server sometimes returns only the abstract, and always does for paywalled reviews;
    PMC asks for a reCAPTCHA after a few scripted requests) is retried and not cached."""
    path = PAGES / (re.sub(r"[^a-zA-Z0-9]", "_", doi) + ("_pmc" if url else "") + ".html")
    if path.exists():
        return path.read_text(errors="replace")
    text = None
    for attempt in range(1 + retries):
        if attempt:
            time.sleep(15 * attempt)
        try:
            r = session.get(url or f"https://www.cochranelibrary.com/cdsr/doi/{doi}/full", timeout=60,
                            headers={"User-Agent": "Mozilla/5.0"})
        except requests.RequestException:
            continue
        time.sleep(PAUSE)
        if r.ok:
            text = r.text
            if full_criteria(lines(text)):
                PAGES.mkdir(parents=True, exist_ok=True)
                path.write_text(text)
                break
    return text


def criteria(doi: str, source: str, session, pmcid: str = None):
    """source "full": the Cochrane /full page; "pmc_full": the PMC copy of the same version (pmcid); "abstract": the
    abstract's Selection criteria (not used for the reported data)."""
    url = f"https://pmc.ncbi.nlm.nih.gov/articles/{pmcid}/" if source == "pmc_full" else None
    html = page(doi, session, retries=0 if source == "abstract" else 4, url=url)
    if html is None:
        return None
    ls = lines(html)
    return abstract_criteria(ls) if source == "abstract" else full_criteria(ls)


def build(limit: int = None):
    """Writes data/raw/cochrane/ and data/raw/cochrane_criteria.jsonl. `limit`: first n reviews only, as a test,
    written to data/raw/cochrane_pilot/ instead."""
    from tqdm.auto import tqdm

    from .data import dta_criteria

    session = requests.Session()
    reviews = tsv("cochrane_reviews.tsv")[:limit]
    records = [r for r in tsv("cochrane_records.tsv") if not limit or r["review_id"] in {v["review_id"] for v in reviews}]
    dta = tsv("dta_reviews.tsv")[:limit]
    out = DATA / "raw" / ("cochrane_pilot" if limit else "cochrane")
    out.mkdir(parents=True, exist_ok=True)
    missing, changed = [], []

    with open(out / "reviews.jsonl", "w") as f:
        for r in tqdm(reviews, desc="Cochrane stage-1 reviews"):
            text = criteria(r["doi"], "full", session)
            sec = sections(text) if text else None
            if sec is None:
                missing.append(r["review_id"])
                continue
            changed += [r["review_id"]] * (sha1(criteria_text(sec)) != r["criteria_sha1"])
            f.write(json.dumps(dict(review_id=r["review_id"], doi=r["doi"], criteria=sec), ensure_ascii=False) + "\n")

    with open(out.parent / ("cochrane_pilot_criteria.jsonl" if limit else "cochrane_criteria.jsonl"), "w") as f:
        for r in tqdm(dta, desc="Cochrane stage-2 reviews"):
            text = criteria(r["doi"], r["criteria_source"], session, r.get("pmcid") or None)
            if text is None:
                missing.append(r["review_id"])
                continue
            changed += [r["review_id"]] * (sha1(dta_criteria(text)) != r["criteria_sha1"])
            f.write(json.dumps(dict(review=r["review_id"], doi=r["doi"], criteria_source=r["criteria_source"],
                                    criteria=text), ensure_ascii=False) + "\n")

    text = pubmed.fetch(sorted({r["pmid"] for r in records}))
    with open(out / "records.jsonl", "w") as f:
        for r in records:  # every listed record, in this order (it fixes the training order)
            t = text[r["pmid"]]
            f.write(json.dumps(dict(review_id=r["review_id"], record_id=f"pmid:{r['pmid']}", pmid=r["pmid"],
                                    title=t["title"], abstract=t["abstract"], label_final=int(r["label"])),
                               ensure_ascii=False) + "\n")

    print(f"{len(reviews) + len(dta) - len(missing)} of {len(reviews) + len(dta)} reviews, {len(records):,} records")
    print(f"no criteria (run build() again: cached pages are kept, the rest is retried; or save the /full page "
          f"with your own access to {PAGES}): {missing}")
    print(f"criteria differ from the ones we trained on: {len(changed)} {changed[:20]}")
    return missing, changed
