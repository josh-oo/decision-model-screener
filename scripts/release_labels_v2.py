"""Write release/labels/cochrane_reviews.tsv and cochrane_records.tsv from the v2 stage-1 build
(data/processed/cochrane_v2/train_neg1, rules of 2026-11-26). cochrane_records.tsv is in training order: the build's
records shuffled once (seed 0); release/screener/data.cochrane_rows keeps the file order.
  .venv/bin/python scripts/release_labels_v2.py"""
import csv, json, random, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "release"))
from screener.cochrane import sha1  # noqa: E402
from screener.prompt import criteria_text  # noqa: E402

SRC = ROOT / "data/processed/cochrane_v2/train_neg1"
reviews = [json.loads(l) for l in open(SRC / "reviews.jsonl")]
records = [json.loads(l) for l in open(SRC / "records.jsonl")]
random.Random(0).shuffle(records)
with open(ROOT / "release/labels/cochrane_reviews.tsv", "w", newline="") as f:
    w = csv.writer(f, delimiter="\t", lineterminator="\n")
    w.writerow(["review_id", "doi", "criteria_sha1"])
    for r in sorted(reviews, key=lambda r: r["review_id"]):
        w.writerow([r["review_id"], r["doi"], sha1(criteria_text(r["criteria"]))])
with open(ROOT / "release/labels/cochrane_records.tsv", "w", newline="") as f:
    w = csv.writer(f, delimiter="\t", lineterminator="\n")
    w.writerow(["review_id", "pmid", "label"])
    for r in records:
        w.writerow([r["review_id"], r["pmid"], r["label_final"]])
print(f"{len(reviews)} reviews, {len(records):,} records ({sum(r['label_final'] for r in records):,} positive)")
