"""Score the train rows of a OneJev data set with a trained OneJev slot model (teacher scores for distillation).

  python scripts/score_onejev_train.py --run <teacher run dir name> --data <onejev data dir name> --model <path> \
      --adapter <dir> --step N --gpu 1

Same rendering and readout as scripts/score_onejev.py (frozen production prompt, no option permutation, indent-2
state; P(include) = softmax over the two option letters, taken for "yes"). Every train row is scored (asserted), also
the few that training drops for length. The teacher has seen these rows in training (as in FINDINGS entry 15); only
train rows are scored, so val and test labels play no part.

Scores in chunks of --chunk rows, each cached on disk (runs/<run>/train_scores/step-NNNNNN.parts/), so an interrupted
run resumes; the final file is runs/<run>/train_scores/step-NNNNNN.jsonl with row, review_id, record_id, label, p.
"""
import argparse, json, os, sys, time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "external" / "OneJev"))

ap = argparse.ArgumentParser()
ap.add_argument("--run", required=True, help="teacher run directory name under runs/")
ap.add_argument("--data", required=True, help="directory name under data/processed/onejev/")
ap.add_argument("--model", required=True, help="base model directory")
ap.add_argument("--adapter", required=True, help="LoRA adapter directory (merged into the base before scoring)")
ap.add_argument("--step", type=int, required=True, help="training step of the adapter (names the output)")
ap.add_argument("--gpu", default="1", help="physical GPU index")
ap.add_argument("--batch-tokens", type=int, default=32768)
ap.add_argument("--chunk", type=int, default=10000)
args = ap.parse_args()

os.environ["CUDA_DEVICE_ORDER"] = "PCI_BUS_ID"
os.environ["CUDA_VISIBLE_DEVICES"] = args.gpu

src = ROOT / "data" / "processed" / "onejev" / args.data
out_dir = ROOT / "runs" / args.run / "train_scores"
out = out_dir / f"step-{args.step:06d}.jsonl"
parts = out_dir / f"step-{args.step:06d}.parts"
assert not out.exists(), f"{out} exists"
parts.mkdir(parents=True, exist_ok=True)

rows = [json.loads(l) for l in open(src / "train.jsonl")]
meta = [json.loads(l) for l in open(src / "train.meta.jsonl")]
assert len(rows) == len(meta)
print(f"train: {len(rows)} rows from {args.data}", flush=True)

import torch  # noqa: E402
from train import common  # noqa: E402  (OneJev)

bundle = common.load_bundle(args.model, device="cuda:0", dtype="bfloat16")
from peft import PeftModel  # noqa: E402
bundle.model = PeftModel.from_pretrained(bundle.model, args.adapter).merge_and_unload()
bundle.model.eval()

t_all = time.time()
for c0 in range(0, len(rows), args.chunk):
    part = parts / f"{c0:07d}.jsonl"
    if part.exists():
        continue
    chunk = rows[c0:c0 + args.chunk]
    t0 = time.time()
    with torch.autocast("cuda", dtype=torch.bfloat16):
        scored = common.collect_slot_logits(bundle, chunk, max_len=10**6, batch_tokens=args.batch_tokens, max_rows=64,
                                            device="cuda:0", quiet=True)
    assert len(scored) == len(chunk) and sorted(s.idx for s in scored) == list(range(len(chunk))), "rows were skipped"
    recs = [None] * len(chunk)
    for s in scored:
        assert s.labels == ["yes", "no"]
        i = c0 + s.idx
        p = torch.softmax(torch.tensor(s.logits, dtype=torch.float32), -1)[0].item()
        recs[s.idx] = {"row": i, "review_id": meta[i]["review_id"], "record_id": meta[i]["record_id"],
                       "label": rows[i]["target"]["yes"], "p": p}
    tmp = part.with_suffix(".tmp")
    with open(tmp, "w") as f:
        for r in recs:
            f.write(json.dumps(r) + "\n")
    tmp.rename(part)
    print(f"rows {c0}-{c0 + len(chunk)}: {time.time() - t0:.0f} s", flush=True)

with open(out, "w") as f:
    for part in sorted(parts.glob("*.jsonl")):
        f.write(part.read_text())
n = sum(1 for _ in open(out))
assert n == len(rows), f"{n} scores for {len(rows)} rows"
recs = [json.loads(l) for l in open(out)]
inc = [r["p"] for r in recs if r["label"] == 1]
exc = [r["p"] for r in recs if r["label"] == 0]
print(f"wrote {out}: {n} rows, mean p includes {sum(inc) / len(inc):.3f}, excludes {sum(exc) / len(exc):.3f}, "
      f"{time.time() - t_all:.0f} s", flush=True)
