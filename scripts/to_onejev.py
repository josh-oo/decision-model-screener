"""Convert a request set into OneJev's training format (one row per record, review first in the state).

  python scripts/to_onejev.py --requests <request set name>

OneJev (external/OneJev, Apache-2.0) trains a slot-readout decision model: the prompt is
system + <state> + "Question: ... Options: A. yes: ... B. no: ... Answer with one letter: A, B." and the answer is
read from the language-model logits of the option letters at the last token. Its rows are
{"id", "source", "state", "question", "target"}.

Mapping (nothing else changes; same records, labels and question text as the request set):
  state    = {"review": ..., "record": ...}   review first, so the review is a shared prefix for vLLM prefix caching;
                                              inner keys as in the request file
  question = {"type": "noul", "instructions": <the request's include instructions>}
  target   = {"yes": label, "no": 1 - label}

Writes data/processed/onejev/<requests>__review-first/{train,val}.jsonl (+ the .meta.jsonl files copied, same row
order) and config.json. Val keeps every record; labels never enter the val prompt.
"""
import argparse, json, shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
REQ = ROOT / "data" / "processed" / "training" / "requests"

ap = argparse.ArgumentParser()
ap.add_argument("--requests", required=True)
ap.add_argument("--layout", choices=["state", "slot"], default="state",
                help="state: review + record in the state; slot: review in the state, record in the question (scripts/slot_format.py)")
args = ap.parse_args()

src = REQ / args.requests
out = ROOT / "data" / "processed" / "onejev" / (f"{args.requests}__review-first" if args.layout == "state" else f"{args.requests}__slot")
import sys
sys.path.insert(0, str(ROOT / "scripts"))
import slot_format as sf
out.mkdir(parents=True, exist_ok=True)

for split in ("train", "val"):
    meta = [json.loads(l) for l in open(src / f"{split}.meta.jsonl")]
    n = 0
    with open(src / f"{split}.jsonl") as fin, open(out / f"{split}.jsonl", "w") as fout:
        for line, m in zip(fin, meta):
            r = json.loads(line)
            assert set(r["state"]) == {"review", "record"} and set(r["questions"]) == {"include"}
            q = r["questions"]["include"]
            assert q["type"] == "noul" and set(q) == {"type", "instructions", "label"}
            y = float(q["label"])
            fout.write(json.dumps({
                "id": f"{m['review_id']}|{m['record_id']}",
                "source": m.get("label_source", "synergy"),
                "task": "screening",
                "state": ({"review": r["state"]["review"], "record": r["state"]["record"]} if args.layout == "state"
                          else sf.state(r["state"]["review"])),
                "question": {"type": "noul", "instructions": q["instructions"] if args.layout == "state"
                             else sf.question(r["state"]["record"])},
                "target": {"yes": y, "no": 1.0 - y},
            }, ensure_ascii=False) + "\n")
            n += 1
    assert n == len(meta), f"{split}: {n} rows vs {len(meta)} meta rows"
    shutil.copy(src / f"{split}.meta.jsonl", out / f"{split}.meta.jsonl")
    print(f"{split}: {n:,} rows")

(out / "config.json").write_text(json.dumps({"requests": args.requests, "state_order": "review-first", "layout": args.layout,
                                             "format": "OneJev unified rows", "target": "yes = label"}, indent=2))
print("wrote", out)
