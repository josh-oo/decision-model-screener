"""Stage 1 training data from criterion questions only (user, 2026-12-02): data/release_critq/.

  .venv/bin/python scripts/build_critq_train.py

One factor against the final recipe: the Stage 1 rows (data/release/rows/cochrane) are replaced by question rows. For
every Stage 1 review, every INCLUDED record (target yes in the Stage 1 rows) gets one row per question of
data/release/rows/cochrane_critq/questions_contrast.json (cleaned-GEPA include questions + Haiku contrast exclusions;
user: "all include and exclude questions for each positive item"): include -> yes, exclude -> no. The excluded
records (PubMed similar articles) get no rows. Row format as the release rows: state {"record": {title, abstract}},
noul question = the criterion question. Stage 2 (rows/dta) and the benchmark rows are symlinks to data/release.
"""
import json
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC, DST = ROOT / "data/release/rows", ROOT / "data/release_critq/rows"
Q = json.loads((SRC / "cochrane_critq/questions_contrast.json").read_text())
failed = Q.pop("_about").split("failed: ")[-1]
assert failed == "[]", f"contrast generation failed for {failed}: retry first"

(DST / "cochrane").mkdir(parents=True, exist_ok=True)
for d in ("dta", "benchmark"):
    if not (DST / d).exists():
        (DST / d).symlink_to(SRC / d, target_is_directory=True)

n, rev_with_rows, recs = Counter(), set(), 0
with open(DST / "cochrane/train.jsonl", "w") as fr, open(DST / "cochrane/train.meta.jsonl", "w") as fm:
    for l, m in zip(open(SRC / "cochrane/train.jsonl"), open(SRC / "cochrane/train.meta.jsonl")):
        r, m = json.loads(l), json.loads(m)
        if r["target"]["yes"] < 0.5:
            continue
        rid = m["review_id"]
        rec = json.loads(r["question"]["instructions"].split("Record:\n", 1)[1])
        recs += 1
        for j, (t, s, q) in enumerate(Q[rid]):
            y = 1.0 if t == "include" else 0.0
            fr.write(json.dumps({"id": f"{rid}|{m['record_id']}|q{j}", "source": "cochrane_critq", "task": "screening",
                                 "state": {"record": rec}, "question": {"type": "noul", "instructions": q},
                                 "target": {"yes": y, "no": 1.0 - y}}, ensure_ascii=False) + "\n")
            fm.write(json.dumps({"review_id": rid, "record_id": m["record_id"], "q": j, "type": t, "section": s,
                                 "label_source": "cochrane_included"}) + "\n")
            n[t] += 1
            rev_with_rows.add(rid)
summary = {"reviews": len(rev_with_rows), "included_records": recs, "rows": dict(n), "rows_total": sum(n.values()),
           "questions": "data/release/rows/cochrane_critq/questions_contrast.json"}
(DST / "cochrane/summary.json").write_text(json.dumps(summary, indent=1))
print(json.dumps(summary, indent=1))
