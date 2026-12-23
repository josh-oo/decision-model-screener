"""Sum training GPU hours over the training runs reported in the paper (results/compute/paper_runs.txt; user,
2026-12-22: only runs that got into the paper; pilots, aborted starts and unreported variants are not counted).
<run>/log.jsonl with elapsed_s per step and a final {"event": "done"} line; GPUs = world_size in args.json (default 1).

  .venv/bin/python scripts/training_gpu_hours.py runs results/compute/training_gpu_hours.csv
"""
import json, os, sys, glob, csv

root = sys.argv[1]
PAPER = [l.strip() for l in open("results/compute/paper_runs.txt") if l.strip()]
rows = []

for log in glob.glob(f"{root}/**/log.jsonl", recursive=True):
    d = os.path.dirname(log)
    el, done, steps = 0.0, False, 0
    try:
        for line in open(log):
            try:
                r = json.loads(line)
            except Exception:
                continue
            if "elapsed_s" in r:
                el = max(el, float(r["elapsed_s"]))
            if r.get("event") == "done":
                done = True
            if "step" in r:
                steps = max(steps, r["step"])
    except Exception:
        continue
    if el == 0:
        continue
    ws = 1
    a = os.path.join(d, "args.json")
    model = ""
    if os.path.exists(a):
        aj = json.load(open(a))
        ws = aj.get("world_size") or 1
        model = os.path.basename(os.path.dirname(os.path.dirname(aj.get("model") or ""))) or aj.get("model", "")
    rows.append(dict(run=os.path.relpath(d, root), kind="ours", done=done, steps=steps,
                     gpus=ws, hours=el / 3600, gpu_hours=el * ws / 3600, model=model, est=False))

missing = set(PAPER) - {r["run"] for r in rows}
assert not missing, f"paper runs without a training log: {sorted(missing)}"
rows = sorted((r for r in rows if r["run"] in PAPER), key=lambda r: r["run"])
with open(sys.argv[2], "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0]))
    w.writeheader()
    w.writerows(rows)

def tot(sel):
    return sum(r["gpu_hours"] for r in sel)

print(f"paper runs: {len(rows)}  total GPU h: {tot(rows):.1f}")
print(f"  unfinished: {sum(not r['done'] for r in rows)}")
print(f"  multi-GPU runs: {[ (r['run'], r['gpus']) for r in rows if r['gpus'] != 1]}")
by = {}
for r in rows:
    by.setdefault(r["run"].split("/")[0], []).append(r)
print("by top-level dir:")
for k, v in sorted(by.items(), key=lambda kv: -tot(kv[1])):
    print(f"  {tot(v):7.1f} h  {len(v):3d} runs  {k}")
