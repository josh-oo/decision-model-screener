"""Input ablation "review title + criteria" (user, 2026-12-01): copy of the release rows with the review title added to
the review state, before the criteria. Same rows, records, labels and order; only state.review changes from
{"criteria": c} to {"title": t, "criteria": c}.

Titles: Cochrane stage-1 reviews from data/processed/cochrane_v2/reviews.jsonl (Cochrane Library page title); DTA,
val and test reviews from the CLEF TAR topic files ("Title:" line). Every review must have a title (asserted).

  python3 scripts/add_review_title.py     # writes data/release_title/rows/{cochrane,dta,benchmark}/
Then train/score with SCREENER_DATA=data/release_title (runs/title-ablation.sh).
"""
import glob
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC, DST = ROOT / "data/release/rows", ROOT / "data/release_title/rows"
FILES = ["cochrane/train", "dta/train", "benchmark/val", "benchmark/test", "benchmark/test_other"]

titles = {}
for line in open(ROOT / "data/processed/cochrane_v2/reviews.jsonl"):
    r = json.loads(line)
    titles[r["review_id"]] = r["title"].strip()
for f in glob.glob(str(ROOT / "data/release/raw/clef_tar/*/**/topics/*"), recursive=True):
    txt = open(f, errors="replace").read()
    topic, title = re.search(r"Topic:\s*(\S+)", txt), re.search(r"Title:\s*(.+)", txt)
    if topic and title:
        assert topic.group(1) not in titles or titles[topic.group(1)] == title.group(1).strip(), topic.group(1)
        titles[topic.group(1)] = title.group(1).strip()

for name in FILES:
    out = DST / f"{name}.jsonl"
    out.parent.mkdir(parents=True, exist_ok=True)
    meta = SRC / f"{name}.meta.jsonl"
    out.with_name(meta.name).unlink(missing_ok=True)
    out.with_name(meta.name).symlink_to(meta)
    n = 0
    with open(SRC / f"{name}.jsonl") as fin, open(out, "w") as fout:
        for line in fin:
            row = json.loads(line)
            rid = row["id"].split("|")[0]
            assert list(row["state"]["review"]) == ["criteria"], row["id"]
            row["state"]["review"] = {"title": titles[rid], "criteria": row["state"]["review"]["criteria"]}
            fout.write(json.dumps(row, ensure_ascii=False) + "\n")
            n += 1
    print(f"{name}: {n:,} rows")
