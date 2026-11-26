"""Benchmark and training rows.

  benchmark   CLEF TAR 2019 Task 2 Intervention: 17 val reviews (development) and 20 test reviews, every record kept
  test_other  the other 11 CLEF TAR 2019 Task 2 test reviews (DTA 8, Qualitative 2, Prognosis 1), held out
  stage 1     Cochrane reviews: criteria, included studies (label 1) and PubMed similar articles (label 0)
  stage 2     the DTA part of the CLEF TAR 2019 development set (71 Cochrane DTA reviews), abstract-level labels
"""
import json
import math
import os
import random
import re
import subprocess
import xml.etree.ElementTree as ET
from collections import defaultdict

from . import DATA, pubmed
from .prompt import criteria_text, row

CLEF_REPO = "https://github.com/CLEF-TAR/tar"
CLEF_COMMIT = "dbc13d02bb3e2f8ebc90e62ff47f5eb591e5ca20"
CLEF_PATHS = ["2018-TAR/Task2", "2019-TAR/Task1", "2019-TAR/Task2"]

VAL = ["CD005139", "CD005253", "CD006715", "CD007868", "CD008018", "CD008170", "CD008201", "CD010019", "CD010355",
       "CD010526", "CD010778", "CD011380", "CD011436", "CD012120", "CD012223", "CD012347", "CD012521", "CD012930"]
TEST = ["CD000996", "CD001261", "CD004414", "CD006468", "CD007867", "CD009069", "CD009642", "CD010038", "CD010239",
        "CD010558", "CD010753", "CD011140", "CD011571", "CD011768", "CD011977", "CD012069", "CD012164", "CD012342",
        "CD012455", "CD012551"]
TEST_OTHER = {"dta": ["CD008874", "CD009044", "CD011686", "CD012080", "CD012233", "CD012567", "CD012669", "CD012768"],
              "qualitative": ["CD011558", "CD011787"], "prognosis": ["CD012661"]}
CLEF2019 = {  # split -> parts (reviews, qrels path with {} = abs/content, criteria folder)
    "val": [dict(reviews=VAL, qrels="2019-TAR/Task2/Training/Intervention/qrels/full.train.int.{}.2019.qrels",
                 criteria="2019-TAR/Task1/Training/Intervention/protocols/")],
    "test": [dict(reviews=TEST, qrels="2019-TAR/Task2/Testing/Intervention/qrels/full.test.intervention.{}.2019.qrels",
                  criteria="2019-TAR/Task1/Testing/Intervention/protocals/")],
    "test_other": [dict(reviews=ids, qrels=f"2019-TAR/Task2/Testing/{d}/qrels/full.test.{t}.{{}}.2019.qrels",
                        criteria=f"2019-TAR/Task1/Testing/{d}/protocals/")
                   for t, ids in TEST_OTHER.items() for d in [t.upper() if t == "dta" else t.capitalize()]],
}
HELD_OUT = ("val", "test", "test_other")   # every split whose papers are removed from training (leakage guard)
XML_SECTIONS = {"TypesofStudies": "studies", "TypesofParticipants": "participants",
                "TypesofInterventions": "interventions", "TypesofOutcomeMeasures": "outcomes",
                # other review types (test_other): rendered under their own heading
                "IndexTests": "Index tests", "TargetConditions": "Target conditions",
                "ReferenceStandards": "Reference standards"}


def read(path):
    with open(path) as f:
        return [json.loads(line) for line in f]


def write(name: str, split: str, rows: list, meta: list):
    out = DATA / "rows" / name
    out.mkdir(parents=True, exist_ok=True)
    with open(out / f"{split}.jsonl", "w") as f, open(out / f"{split}.meta.jsonl", "w") as fm:
        for r, m in zip(rows, meta, strict=True):
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
            fm.write(json.dumps(m) + "\n")
    print(f"{name}/{split}: {len(rows):,} rows, mean target {sum(r['target']['yes'] for r in rows) / len(rows):.3f}")


def clef_repo():
    path = DATA / "raw" / "clef_tar"
    if not path.exists():
        subprocess.run(["git", "clone", "--filter=blob:none", "--no-checkout", CLEF_REPO, str(path)], check=True)
        subprocess.run(["git", "-C", str(path), "sparse-checkout", "set", *CLEF_PATHS], check=True)
        subprocess.run(["git", "-C", str(path), "checkout", CLEF_COMMIT], check=True)
    return path


def qrels(path) -> dict:
    out = {}
    for line in open(path):
        if line.strip():
            review, _, pmid, label = line.split()
            out[review, pmid] = int(label) > 0
    return out


def clef2019_ids(split: str) -> list:
    return [rid for cfg in CLEF2019[split] for rid in cfg["reviews"]]


def clef2019(split: str):
    """Reviews (criteria None where CLEF TAR has no criteria file) and every (review, record) pair of a split."""
    repo = clef_repo()
    reviews, records = {}, []
    for cfg in CLEF2019[split]:
        labels = {level: qrels(repo / cfg["qrels"].format(level)) for level in ("abs", "content")}
        for rid in cfg["reviews"]:
            xml = repo / cfg["criteria"] / f"{rid}.xml"
            criteria = None
            if xml.exists():
                root = ET.parse(xml).getroot()
                criteria = criteria_text({k: (root.findtext(tag) or "").strip()
                                          for tag, k in XML_SECTIONS.items()}) or None
                assert {c.tag for c in root} <= set(XML_SECTIONS) | {"Objectives"}, f"{rid}: unknown criteria tag"
            reviews[rid] = criteria
            records += [dict(review_id=rid, pmid=pmid, label_abstract=int(y),
                             label_final=int(labels["content"][r, pmid]))
                        for (r, pmid), y in labels["abs"].items() if r == rid]
    text = pubmed.fetch(sorted({r["pmid"] for r in records}))
    for r in records:
        r.update(title=text[r["pmid"]]["title"], abstract=text[r["pmid"]]["abstract"])
    return reviews, records


def benchmark_rows(split: str):
    """Rows of every review with criteria (all val/test reviews but CD008201); no record is dropped."""
    reviews, records = clef2019(split)
    rows, meta = [], []
    for r in records:
        if reviews[r["review_id"]] is None:
            continue
        rows.append(row(r["review_id"], f"pmid:{r['pmid']}", "abstract", reviews[r["review_id"]], r,
                        r["label_abstract"]))
        meta.append(dict(review_id=r["review_id"], record_id=f"pmid:{r['pmid']}", label_source="abstract",
                         label_abstract=r["label_abstract"], label_final=r["label_final"]))
    return rows, meta


def held_out_records():
    """Every record (any label) of every held-out review: the papers training must not contain."""
    return {split: data for split in HELD_OUT for data in [clef2019(split)]}


def cochrane_rows(path):
    """Stage 1 from the Cochrane build (reviews.jsonl, records.jsonl): one row per included study or negative, in
    the order of the records.
    labels/cochrane_records.tsv is already clean (no paper of a held-out review; 1_data.ipynb asserts it)."""
    reviews = {r["review_id"]: r for r in read(path / "reviews.jsonl")}
    records = read(path / "records.jsonl")
    rows, meta = [], []
    for r in records:  # file order = training order (labels/cochrane_records.tsv, shuffled once when written)
        rows.append(row(r["review_id"], r["record_id"], "cochrane", criteria_text(reviews[r["review_id"]]["criteria"]),
                        r, r["label_final"]))
        meta.append(dict(review_id=r["review_id"], record_id=r["record_id"], label_source="cochrane"))
    return rows, meta


def dta_criteria(markdown: str) -> str:
    """'#### Section' blocks of the Cochrane criteria page -> 'Section: text' lines, as the val criteria."""
    out, head, buf = [], None, []
    for line in markdown.splitlines():
        m = re.match(r"^#{2,6}\s*(.+?)\s*$", line)
        if m:
            if head and buf:
                out.append(f"{head}: " + "\n".join(buf).strip())
            head, buf = (None if m.group(1).lower().startswith("criteria for considering") else m.group(1)), []
        elif line.strip():
            buf.append(line.strip())
    if head and buf:
        out.append(f"{head}: " + "\n".join(buf).strip())
    return "\n".join(out) if out else markdown.strip()


def dta_rows(cochrane_criteria, held_out_keys: set, ratios=(1, 3), seed: int = 0) -> dict:
    """Stage 2 (decision 2026-11-26): the DTA part of the official CLEF TAR 2019 development set, i.e. the 72 DTA
    topics of the 2018 Task 2 Training and Testing topic files (their 2018 "full" abstract-level qrels are the 2019
    development qrels), minus the topic that is also a 2019 test review (CD011686): 71 topics.
    Per topic all includes and, per include, `ratio` excludes. The excludes come from one fixed random order per topic
    (seed 0); after the leakage guard (held-out papers by PMID before the text fetch, by title after it) and dropping
    records without abstract, ratio r takes the first r valid excludes per valid include, so the 1:1 rows are a subset
    of the 1:3 rows. Returns {ratio: (rows, meta)}. Same as scripts/build_dta71.py (development rows of FINDINGS 37)."""
    held_reviews = {rid for split in HELD_OUT for rid in clef2019_ids(split)}
    task2 = clef_repo() / "2018-TAR" / "Task2"
    topics = sorted(set(os.listdir(task2 / "Training" / "topics")) | set(os.listdir(task2 / "Testing" / "topics")))
    topics = [t for t in topics if t not in held_reviews]
    criteria = {r["review"]: r["criteria"] for r in read(cochrane_criteria) if r.get("criteria")}
    assert not [t for t in topics if t not in criteria], "stage-2 topics without criteria: run cochrane.build()"
    labels = defaultdict(dict)
    for part, name in (("Training", "full.train.abs.2018.qrels"), ("Testing", "full.test.abs.2018.qrels")):
        for (t, p), y in qrels(task2 / part / "qrels" / name).items():
            labels[t][p] = int(y)
    rng = random.Random(seed)
    pos, order, n_pmid = {}, {}, 0
    for t in topics:
        clean = {p: y for p, y in labels[t].items() if "pmid:" + p not in held_out_keys}
        n_pmid += len(labels[t]) - len(clean)
        pos[t] = sorted(p for p, y in clean.items() if y)
        order[t] = rng.sample(sorted(p for p, y in clean.items() if not y), len(clean) - len(pos[t]))

    def valid(p, text):
        rec = text.get(p) or {}
        return rec.get("abstract", "").strip() and not paper_keys(rec) & held_out_keys

    top = max(ratios)
    take = {t: math.ceil((top + 1) * len(pos[t])) for t in topics}  # fetch a few more excludes than needed
    while True:
        text = pubmed.fetch(sorted({p for t in topics for p in pos[t] + order[t][:take[t]]}))
        short = []
        for t in topics:
            vp = [p for p in pos[t] if valid(p, text)]
            vn = [p for p in order[t][:take[t]] if valid(p, text)]
            if len(vn) < top * len(vp) and take[t] < len(order[t]):
                short.append(t)
                take[t] = min(len(order[t]), take[t] + 2 * len(pos[t]) + 20)
        if not short:
            break
    n_title = sum(bool(paper_keys(text.get(p) or {}) & held_out_keys) for t in topics for p in pos[t] + order[t][:take[t]])
    print(f"dta: {len(topics)} topics; {n_pmid:,} pool records left out by PMID, {n_title} fetched records by title")
    out = {}
    for ratio in ratios:
        picked = []
        for t in topics:
            vp = [p for p in pos[t] if valid(p, text)]
            vn = [p for p in order[t][:take[t]] if valid(p, text)][:ratio * len(vp)]
            picked += [(t, p, 1) for p in vp] + [(t, p, 0) for p in vn]
        random.Random(seed).shuffle(picked)
        rows = [row(t, f"pmid:{p}", "clefdta2019dev", dta_criteria(criteria[t]), text[p], y) for t, p, y in picked]
        meta = [dict(review_id=t, record_id=f"pmid:{p}", label_source="abstract") for t, p, _ in picked]
        out[ratio] = (rows, meta)
    return out


def norm_title(t):
    return re.sub(r"[^a-z0-9]+", " ", (t or "").lower()).strip()


def paper_keys(rec: dict) -> set:
    """PMID, DOI and title (30 characters or more) of a record, to find the same paper in another data set."""
    keys = set()
    if rec.get("pmid"):
        keys.add("pmid:" + rec["pmid"])
    if rec.get("doi"):
        keys.add("doi:" + re.sub(r"^https?://(dx\.)?doi\.org/", "", rec["doi"].strip().lower()))
    if len(norm_title(rec.get("title"))) >= 30:
        keys.add("title:" + norm_title(rec["title"]))
    return keys
