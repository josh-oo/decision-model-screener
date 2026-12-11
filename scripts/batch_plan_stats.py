"""Rebuild the micro-batch and step plan of a finished training run from its args.json (tokenizer only, no model, no
GPU) and print what one forward pass (micro-batch) and one optimizer step hold. Uses OneJev's own plan_epoch and
plan_steps, so the plan is the one the run trained on (check: steps and rows/step equal the run's log.jsonl).
FINDINGS entry 70; paper Experimental Setup, Implementation details (batch sentence).

  CUDA_VISIBLE_DEVICES= .venv/bin/python scripts/batch_plan_stats.py <run in runs/final> > results/batch_plan/<run>.txt
"""
import argparse, json, statistics as st, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "external/OneJev"))
from train import sft, common

run = ROOT / "runs/final" / sys.argv[1]
a = json.loads((run / "args.json").read_text())
world = a.pop("world_size")
args = argparse.Namespace(**a)
rows = common.load_rows(args.train_file, limit=args.limit, split=args.split)
bundle = common.load_bundle(args.model, device="cpu", dtype=args.dtype, train=True, multimodal=args.multimodal,
                            chat_template=args.chat_template, load_model=False)
batches, dropped, lengths = sft.plan_epoch(bundle, rows, args, 0, 0, 1)
steps = sft.plan_steps(batches, lengths, world, args.accum_rows)
n = [len(b) for b in batches]
width = [max(lengths[i] for i in b) for b in batches]
padded = [k * w for k, w in zip(n, width)]
real = [sum(lengths[i] for i in b) for b in batches]
def q(x, name):
    s = sorted(x)
    print(f"  {name:<34} min {s[0]:>7} p10 {s[len(s)//10]:>7} median {s[len(s)//2]:>7} mean {st.mean(s):>9.1f} "
          f"p90 {s[len(s)*9//10]:>7} max {s[-1]:>7}")
print(f"{sys.argv[1]}: {len(rows)} rows, {dropped} over max_len, {len(batches)} micro-batches, {len(steps)} steps")
print("per micro-batch (one forward pass):")
q(n, "rows"); q(width, "longest row = tensor width"); q(padded, "padded tokens = rows x width"); q(real, "real tokens")
print(f"  micro-batches at the 64-row cap: {sum(k == 64 for k in n)}; single-row: {sum(k == 1 for k in n)}; "
      f"padding share {1 - sum(real) / sum(padded):.1%}")
flat = [[b for per in s for b in per] for s in steps]
print("per optimizer step:")
q([len(s) for s in flat], "micro-batches"); q([sum(len(b) for b in s) for s in flat], "rows")
q([sum(lengths[i] for b in s for i in b) for s in flat], "real tokens")
print("  last step rows:", sum(len(b) for b in flat[-1]))
print("first step, micro-batch by micro-batch (rows x width = padded):")
for b in flat[0]:
    w = max(lengths[i] for i in b)
    print(f"  {len(b):>3} x {w:>5} = {len(b) * w:>6}")
