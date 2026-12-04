"""Stage-2 data for the TREC CT training-data ablation (user, 2026-12-01): rows/dta + TREC CT 2021 rows, 1:1.

  python3 -I scripts/trec_ct_train_rows.py

Writes data/release/rows/dta_trec/{train.jsonl, train.meta.jsonl}:
- all 14,238 rows of rows/dta (unchanged, same order first);
- 14,238 TREC CT 2021 rows from data/trec_ct/2021.jsonl (scripts/trec_ct_rows.py; the same 3-option Choice format the
  models are evaluated with: state = trial, question = patient + options), after removing every pair whose trial is
  also judged in 2022 (leakage guard: 2022 is the test year; patients differ between years by construction). Of the
  29,707 remaining pairs: all eligible (4,659) and all excluded (5,002), filled up with a random sample (seed 0) of the
  not-relevant pairs (4,577 of 20,046), so the three classes are about equal.
Fixed before any training; nothing is chosen on TREC data.
"""
import json, random
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC, OUT = ROOT / "data/release/rows/dta", ROOT / "data/release/rows/dta_trec"

dta = [l for l in open(SRC / "train.jsonl")]
dta_meta = [l for l in open(SRC / "train.meta.jsonl")]
t22 = {json.loads(l)["trial"] for l in open(ROOT / "data/trec_ct/2022.meta.jsonl")}
rows = [json.loads(l) for l in open(ROOT / "data/trec_ct/2021.jsonl")]
meta = [json.loads(l) for l in open(ROOT / "data/trec_ct/2021.meta.jsonl")]
pairs = [(r, m) for r, m in zip(rows, meta) if m["trial"] not in t22]
rel = [p for p in pairs if p[1]["label"] != "not relevant"]
nrel = [p for p in pairs if p[1]["label"] == "not relevant"]
n = len(dta)
assert len(rel) < n
take = rel + random.Random(0).sample(nrel, n - len(rel))
random.Random(0).shuffle(take)

OUT.mkdir(parents=True, exist_ok=True)
with open(OUT / "train.jsonl", "w") as fr, open(OUT / "train.meta.jsonl", "w") as fm:
    fr.writelines(dta); fm.writelines(dta_meta)
    for r, m in take:
        fr.write(json.dumps(r, ensure_ascii=False) + "\n")
        fm.write(json.dumps({"review_id": f"trec2021|{m['topic']}", "record_id": f"nct:{m['trial']}",
                             "label_source": "trec_ct_2021"}) + "\n")
print(f"{len(dta)} DTA + {len(take)} TREC rows ({len(pairs)} after removing 2022 trials; "
      f"{dict(Counter(m['label'] for _, m in take))})")
