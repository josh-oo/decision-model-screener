"""Benchmark and training rows.

  benchmark   CLEF TAR 2019 Task 2 Intervention: 17 val reviews (development) and 20 test reviews, every record kept
  test_other  the other 11 CLEF TAR 2019 Task 2 test reviews (DTA 8, Qualitative 2, Prognosis 1), held out
  stage 1     Cochrane reviews: criteria, included studies (label 1) and PubMed similar articles (label 0)
  stage 2     CLEF TAR 2018 Task 2 training topics (Cochrane DTA reviews) with abstract-level labels
"""
import json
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
                "TypesofInterventions": "interventions", "TypesofOutcomeMeasures": "outcomes"}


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


def experiment_order(n: int, other_rows: int = 27_004, seed: int = 17) -> list:
    """Row order of our runs. They shuffled the Cochrane rows together with 27,004 SYNERGY+ rows (seed 17) and later
    left those out (FINDINGS entry 29). A shuffle depends only on the number of items, so shuffling positions the
    same way gives the same order without the SYNERGY+ rows. Since 2026-11-25 the record list has 478 fewer rows
    (papers of the 11 other CLEF TAR 2019 test reviews removed), so the order differs from runs before that."""
    positions = list(range(other_rows + n))
    random.Random(seed).shuffle(positions)
    return [i - other_rows for i in positions if i >= other_rows]


def held_out_records():
    """Every record (any label) of every held-out review: the papers training must not contain."""
    return {split: data for split in HELD_OUT for data in [clef2019(split)]}


def cochrane_rows(path):
    """Stage 1 from the Cochrane build (reviews.jsonl, records.jsonl): one row per included study or negative.
    labels/cochrane_records.tsv is already clean (no paper of a held-out review; 1_data.ipynb asserts it)."""
    reviews = {r["review_id"]: r for r in read(path / "reviews.jsonl")}
    records = read(path / "records.jsonl")
    rows, meta = [], []
    for i in experiment_order(len(records)):
        r = records[i]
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


def dta_rows(cochrane_criteria, held_out_keys: set, neg_ratio: float = 3.0, seed: int = 0):
    """Stage 2: every abstract-level include of the CLEF TAR 2018 training topics plus `neg_ratio` sampled excludes
    per include. Leakage guard: papers that are held-out records (any label) are removed, before sampling by PMID and
    after the text fetch by title; records without abstract are left out. The 30 CLEF TAR 2018 test topics are never
    read."""
    task2 = clef_repo() / "2018-TAR" / "Task2"
    topics = sorted(os.listdir(task2 / "Training" / "topics"))
    assert not set(topics) & set(os.listdir(task2 / "Testing" / "topics"))
    criteria = {r["review"]: r["criteria"] for r in read(cochrane_criteria) if r.get("criteria")}
    labels = defaultdict(dict)
    for (t, p), y in qrels(task2 / "Training" / "qrels" / "full.train.abs.2018.qrels").items():
        labels[t][p] = int(y)
    rng = random.Random(seed)
    picked, n_guard = [], 0
    for t in [t for t in topics if t in criteria]:
        clean = {p: y for p, y in labels[t].items() if "pmid:" + p not in held_out_keys}
        n_guard += len(labels[t]) - len(clean)
        pos = sorted(p for p, y in clean.items() if y)
        neg = sorted(p for p, y in clean.items() if not y)
        picked += [(t, p, 1) for p in pos]
        picked += [(t, p, 0) for p in rng.sample(neg, min(len(neg), round(neg_ratio * len(pos))))]
    text = pubmed.fetch(sorted({p for _, p, _ in picked}))
    n_title = sum(bool(paper_keys(text.get(p) or {}) & held_out_keys) for _, p, _ in picked)
    picked = [(t, p, y) for t, p, y in picked if not paper_keys(text.get(p) or {}) & held_out_keys]
    print(f"dta: {n_guard:,} pool records left out by PMID, {n_title} sampled records by title")
    picked = [(t, p, y) for t, p, y in picked if (text.get(p) or {}).get("abstract", "").strip()]
    rng.shuffle(picked)
    rows = [row(t, f"pmid:{p}", "clefdta2018", dta_criteria(criteria[t]), text[p], y) for t, p, y in picked]
    meta = [dict(review_id=t, record_id=f"pmid:{p}", label_source="abstract") for t, p, _ in picked]
    return rows, meta


def soft_targets(rows: list, teacher: dict, weight: float = 0.5) -> list:
    """Distillation targets: yes = (1 - weight) * label + weight * teacher P(include), matched by row id."""
    out = []
    for r in rows:
        y = (1 - weight) * r["target"]["yes"] + weight * teacher[r["id"]]
        out.append({**r, "target": {"yes": y, "no": 1 - y}})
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
