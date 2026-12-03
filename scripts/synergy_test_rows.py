"""Benchmark rows for the SYNERGY+ test split (23 reviews, 115,054 records; user, 2026-12-03: score with all three
sizes, untrained and trained), plus a leakage check against the training data of the final models.

Source: data/processed/training/{reviews,records}.jsonl (source synergy, split test; built by
scripts/prepare_training_data.py). Criteria: the review's criteria string as it is (SYNERGY+ has free text, no
sections). Row builder: release/screener/prompt.row, the same as the CLEF benchmark rows. No record dropped: no
abstract -> title only; no title and no abstract (3 records) -> empty record, scored as it is.

Meta: label_abstract (None for the 11 reviews without title/abstract labels), label_final (post-full-text, every
review), has_abstract, leak = the paper (PMID or normalized title >= 30 chars) is a training record of the final
models: 1 = positive there, 0 = negative there, -1 = not trained on. Training data checked: stage 1
data/release/rows/cochrane/train (Cochrane, 166,609 rows) and stage 2 data/release/rows/dta/train (CLEF 2018 DTA).
No DOIs in the training rows, so DOI matches are not checked.

  .venv/bin/python scripts/synergy_test_rows.py   -> data/synergy_test/rows/benchmark/synergy_test.jsonl (+ .meta.jsonl)
                                                     results/synergy_test/leakage.json
"""
import collections, json, re, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "release"))
from screener.prompt import row  # noqa: E402

PROC = ROOT / "data/processed/training"
OUT = ROOT / "data/synergy_test/rows/benchmark"
RES = ROOT / "results/synergy_test"


def norm_title(t):
    return re.sub(r"[^a-z0-9]+", " ", (t or "").lower()).strip()


def keys(pmid, title):
    k = set()
    if pmid:
        k.add("pmid:" + str(pmid))
    if len(norm_title(title)) >= 30:
        k.add("title:" + norm_title(title))
    return k


def train_index():
    """paper key -> highest training label, over both stages of the final models."""
    idx = {}
    for stage in ("cochrane", "dta"):
        d = ROOT / "data/release/rows" / stage
        with open(d / "train.jsonl") as f, open(d / "train.meta.jsonl") as fm:
            for line, mline in zip(f, fm, strict=True):
                r, m = json.loads(line), json.loads(mline)
                rec = json.loads(r["question"]["instructions"].split("\nRecord:\n", 1)[1])
                pmid = m["record_id"].split(":", 1)[1] if m["record_id"].startswith("pmid:") else None
                lab = int(r["target"]["yes"] >= 0.5)
                for k in keys(pmid, rec.get("title")):
                    idx[k] = max(idx.get(k, 0), lab)
    return idx


reviews = {r["review_id"]: r for r in map(json.loads, open(PROC / "reviews.jsonl"))
           if r["source"] == "synergy" and r["split"] == "test"}
assert len(reviews) == 23
idx = train_index()
rows, meta = [], []
leak = collections.defaultdict(collections.Counter)
for r in map(json.loads, open(PROC / "records.jsonl")):
    rv = reviews.get(r["review_id"])
    if rv is None:
        continue
    hits = [idx[k] for k in keys(r["pmid"], r["title"]) if k in idx]
    lk = max(hits) if hits else -1
    rows.append(row(r["review_id"], r["record_id"], "synergy", rv["criteria"], r, r["label_final"]))
    meta.append(dict(review_id=r["review_id"], record_id=r["record_id"], label_source="final",
                     label_abstract=r["label_abstract"], label_final=r["label_final"],
                     has_abstract=bool(r["abstract"]), leak=lk))
    c = leak[r["review_id"]]
    c["records"] += 1
    c["includes_final"] += r["label_final"]
    if lk >= 0:
        c["trained_on"] += 1
        c["trained_on_as_positive"] += lk
        c["trained_on_and_include_final"] += r["label_final"]
assert len(rows) == 115_054 and len({m["record_id"] + m["review_id"] for m in meta}) == len(rows)

OUT.mkdir(parents=True, exist_ok=True)
with open(OUT / "synergy_test.jsonl", "w") as f, open(OUT / "synergy_test.meta.jsonl", "w") as fm:
    for r, m in zip(rows, meta):
        f.write(json.dumps(r, ensure_ascii=False) + "\n")
        fm.write(json.dumps(m) + "\n")
tot = sum(leak.values(), collections.Counter())
RES.mkdir(parents=True, exist_ok=True)
(RES / "leakage.json").write_text(json.dumps({"total": tot, "reviews": leak}, indent=1) + "\n")
print(f"{len(rows):,} rows, {len(reviews)} reviews; trained-on papers: {dict(tot)}")
for rid, c in sorted(leak.items()):
    if c["trained_on"]:
        print(rid, dict(c))
