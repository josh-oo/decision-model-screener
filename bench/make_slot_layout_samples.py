"""Throughput samples for the trained causal slot model (FINDINGS entry 21), in its training layout.

  .venv/bin/python bench/make_slot_layout_samples.py

The fixed 5,000-request val sample (sample5000.jsonl, as INFERENCE.md): review = state, record = question
(scripts/slot_format.py), rendered and tokenized by OneJev's production renderer exactly as training and val scoring.
Writes data/processed/bench/tok_slotq_abs.jsonl (the 4,555 records with an abstract) and tok_slotq_title.jsonl (all
5,000 with the abstract removed): row, review_id, record_id, ids.
"""
import json, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "external" / "OneJev"), str(ROOT / "scripts")]
from train import common  # noqa: E402
import slot_format as sf  # noqa: E402

OUT = ROOT / "data/processed/bench"
MODEL = Path.home() / ".cache/huggingface/hub/models--OmniJev--OneJev-0.8B/snapshots/c02e305b430b56c1e82f9675ba8c293a22646891"
b = common.load_bundle(str(MODEL), load_model=False)
sample = [json.loads(l) for l in open(OUT / "sample5000.jsonl")]


def write(name, items):
    n = 0
    with open(OUT / name, "w") as f:
        for r, rec in items:
            row = {"state": sf.state(r["state"]["review"]),
                   "question": {"type": "noul", "instructions": sf.question(rec)}, "target": {"yes": 1.0}}
            ex = common.render_example(row, b.render_prompt, 0)
            assert ex.labels == ["yes", "no"]
            f.write(json.dumps({"row": r["row"], "review_id": r["meta"]["review_id"], "record_id": r["meta"]["record_id"],
                                "ids": b.encode(ex.prompt)}) + "\n")
            n += 1
    print("wrote", name, n)


write("tok_slotq_abs.jsonl", [(r, r["state"]["record"]) for r in sample if r["state"]["record"].get("abstract")])
write("tok_slotq_title.jsonl", [(r, {"title": r["state"]["record"]["title"]}) for r in sample])
print("slot ids A, B:", b.slot_ids[:2])
