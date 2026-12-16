"""Sum training GPU hours over all runs under runs/.

A) Our trainer: <run>/log.jsonl with elapsed_s per step and a final {"event": "done"} line;
   GPUs = world_size in args.json (default 1).
B) HF Trainer (older runs): <run>/checkpoints/checkpoint-*/trainer_state.json; train_runtime if the
   run finished, else wall clock from run_config.json mtime to the last checkpoint's mtime (estimate).
"""
import json, os, sys, glob, csv

root = sys.argv[1]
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

hf_dirs = sorted({os.path.dirname(os.path.dirname(p))
                  for p in glob.glob(f"{root}/**/checkpoint-*/trainer_state.json", recursive=True)})
for cd in hf_dirs:
    d = os.path.dirname(cd)  # run dir (cd = .../checkpoints)
    ckpts = sorted(glob.glob(f"{cd}/checkpoint-*"), key=lambda p: int(p.rsplit("-", 1)[1]))
    st = json.load(open(f"{ckpts[-1]}/trainer_state.json"))
    rt = next((h["train_runtime"] for h in st["log_history"] if "train_runtime" in h), None)
    est = rt is None
    if est:
        start = min(os.path.getmtime(p) for p in glob.glob(f"{d}/*") if not p.endswith("checkpoints"))
        rt = os.path.getmtime(f"{ckpts[-1]}/trainer_state.json") - start
    rows.append(dict(run=os.path.relpath(d, root), kind="hf", done=not est, steps=st["global_step"],
                     gpus=1, hours=rt / 3600, gpu_hours=rt / 3600, model=d.split("/")[-1].split("__")[0], est=est))

rows.sort(key=lambda r: r["run"])
with open(sys.argv[2], "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0]))
    w.writeheader()
    w.writerows(rows)

def tot(sel):
    return sum(r["gpu_hours"] for r in sel)

print(f"runs: {len(rows)}  total GPU h: {tot(rows):.1f}")
for k in ("ours", "hf"):
    s = [r for r in rows if r["kind"] == k]
    print(f"  {k}: {len(s)} runs, {tot(s):.1f} h (unfinished {sum(not r['done'] for r in s)}, "
          f"{tot([r for r in s if not r['done']]):.1f} h; estimated {sum(r['est'] for r in s)})")
print(f"  multi-GPU runs: {[ (r['run'], r['gpus']) for r in rows if r['gpus'] != 1]}")
print(f"  in _aborted: {tot([r for r in rows if '_aborted' in r['run']]):.1f} h")
by = {}
for r in rows:
    by.setdefault(r["run"].split("/")[0], []).append(r)
print("by top-level dir:")
for k, v in sorted(by.items(), key=lambda kv: -tot(kv[1])):
    print(f"  {tot(v):7.1f} h  {len(v):3d} runs  {k}")
