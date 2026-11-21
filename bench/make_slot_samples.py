"""Throughput sample for OneJev slot-readout models: the 4,555 records with an abstract of the fixed 5,000-request
val sample (sample5000.jsonl, the same records as tok_abs.jsonl), tokenized with OneJev's production prompt.

  .venv/bin/python bench/make_slot_samples.py

Writes to data/processed/bench/:
  tok_slot_abs_rf.jsonl   review first in the state (the review is a shared token prefix for prefix caching)
  tok_slot_abs_recf.jsonl record first
Each line: row (val index), review_id, record_id, ids. The answer is the next token after the prompt (A = yes).
"""
import json, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "external" / "OneJev"))
from train import common  # noqa: E402

OUT = ROOT / "data/processed/bench"
MODEL = Path.home() / ".cache/huggingface/hub/models--OmniJev--OneJev-0.8B/snapshots/c02e305b430b56c1e82f9675ba8c293a22646891"
bundle = common.load_bundle(str(MODEL), load_model=False)
sample = [json.loads(l) for l in open(OUT / "sample5000.jsonl")]
sample = [r for r in sample if r["state"]["record"].get("abstract")]

for name, first in (("rf", "review"), ("recf", "record")):
    second = "record" if first == "review" else "review"
    with open(OUT / f"tok_slot_abs_{name}.jsonl", "w") as f:
        for r in sample:
            q = r["questions"]["include"]
            row = {"state": {first: r["state"][first], second: r["state"][second]},
                   "question": {"type": "noul", "instructions": q["instructions"]}, "target": {"yes": 1.0}}
            ex = common.render_example(row, bundle.render_prompt, 0)
            assert ex.labels == ["yes", "no"]
            f.write(json.dumps({"row": r["row"], "review_id": r["meta"]["review_id"], "record_id": r["meta"]["record_id"],
                                "ids": bundle.encode(ex.prompt)}) + "\n")
    print("wrote", name, len(sample))
print("slot token ids A, B:", bundle.slot_ids[:2])
