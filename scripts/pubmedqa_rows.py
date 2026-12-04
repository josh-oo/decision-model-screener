"""PubMedQA (PQA-L) test rows as a three-option Choice question, for the transfer check (FINDINGS, 2026-12-01).

  python3 -I scripts/pubmedqa_rows.py

Input: data/raw/pubmedqa/{ori_pqal.json,test_ground_truth.json} from github.com/pubmedqa/pubmedqa (master, fetched
2026-12-01; sha256 ori_pqal 8b3276be..., test_ground_truth 939fe566...). Setting (as in arXiv 2609.34024, see OPTIONS): reasoning-required (question +
abstract without its conclusion, as distributed in CONTEXTS; LONG_ANSWER not shown), official 500-item test split,
labels yes/no/maybe. The prompt was fixed before any model was scored and is not tuned (no dev split is used).
Writes data/pubmedqa/test.jsonl (rows in the OneJev row format) and test.meta.jsonl (pmid, label, leak flag:
the abstract is a record in the stage-1 Cochrane or stage-2 DTA training rows, as a screening record only).
"""
import ast, json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RAW, OUT = ROOT / "data/raw/pubmedqa", ROOT / "data/pubmedqa"
# Option texts and state layout of Madrid-Garcia & Merino-Barbancho 2026 (arXiv 2609.34024v4, Supplementary S1-S2,
# Jev 1.13 on the same 500 items), so that our scores are comparable item by item with their released outputs.
# Section separator ("\n") is our assumption; the paper does not state it.
OPTIONS = {"yes": "The evidence reported in the abstract supports a positive answer to the research question.",
           "no": "The evidence reported in the abstract supports a negative answer to the research question.",
           "maybe": "The evidence reported in the abstract is inconclusive or mixed, so it supports neither a definite yes nor a definite no."}

pq = json.loads((RAW / "ori_pqal.json").read_text())
test = json.loads((RAW / "test_ground_truth.json").read_text())
seen = set()
for name in ("cochrane", "dta"):
    with open(ROOT / f"data/release/rows/{name}/train.meta.jsonl") as f:
        seen |= {json.loads(l)["record_id"] for l in f}

OUT.mkdir(parents=True, exist_ok=True)
with open(OUT / "test.jsonl", "w") as fr, open(OUT / "test.meta.jsonl", "w") as fm:
    for pmid, label in test.items():
        d = pq[pmid]
        ctx, lab = d["CONTEXTS"], d["LABELS"]
        ctx = ast.literal_eval(ctx) if isinstance(ctx, str) else ctx
        lab = ast.literal_eval(lab) if isinstance(lab, str) else lab
        assert len(ctx) == len(lab) and d["final_decision"] == label, pmid
        abstract = "\n".join(f"{l.strip()}: {c}" for l, c in zip(lab, ctx))
        row = {"id": f"pmid:{pmid}", "source": "pubmedqa", "task": "qa",
               "state": {"Abstract": abstract},
               "question": {"type": "choice", "instructions": d["QUESTION"].strip(), "criteria": OPTIONS},
               "target": {label: 1.0}}
        fr.write(json.dumps(row, ensure_ascii=False) + "\n")
        fm.write(json.dumps({"record_id": f"pmid:{pmid}", "label": label,
                             "in_training_rows": f"pmid:{pmid}" in seen}) + "\n")
print(len(test), "rows,", sum(f"pmid:{p}" in seen for p in test), "abstracts also in training rows")
