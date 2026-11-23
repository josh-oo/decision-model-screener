"""Give a OneJev training run the same files as the Unsloth runs of scripts/train_decision_model.py.

  python scripts/onejev_run_files.py --run <run dir name> --data <onejev data dir name> --model <base model dir>

Writes into runs/<run>/ (OneJev's own args.json and log.jsonl stay):
  train_log.jsonl   {"loss", "grad_norm", "learning_rate", "epoch", "step"} per logged step (from log.jsonl)
  run_config.json   model, revision, requests, build_config, schedule, LoRA, steps, eval steps, ... (from args.json)
  pip_freeze.txt
and rewrites val_metrics.jsonl to exactly {"step", "epoch", metrics...} per line, sorted by step (older lines written
by scripts/score_onejev.py carried extra keys; those move to score_info.jsonl).
"""
import argparse, json, os, subprocess, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ap = argparse.ArgumentParser()
ap.add_argument("--run", required=True); ap.add_argument("--data", required=True); ap.add_argument("--model", required=True)
args = ap.parse_args()
R = ROOT / "runs" / args.run
D = ROOT / "data" / "processed" / "onejev" / args.data
n_train = sum(1 for _ in open(D / "train.jsonl"))
log = [json.loads(l) for l in open(R / "log.jsonl")]
steps = [r for r in log if "examples" in r and "loss" in r]   # training steps (not the final "done" event)

with open(R / "train_log.jsonl", "w") as f:
    for r in steps:
        f.write(json.dumps({"loss": r["loss"], "grad_norm": r["grad_norm"], "learning_rate": r["lr"],
                            "epoch": r["examples"] / n_train, "step": r["step"]}) + "\n")


def epoch_at(step):
    before = [r for r in steps if r["step"] <= step]
    if not step or not before:
        return 0.0
    return round((before[-1]["examples"] + (step - before[-1]["step"]) * before[-1]["rows_per_step"]) / n_train, 2)


METRICS = ["map_abstract", "wss95_abstract", "tnr95_abstract", "r10_abstract", "reviews_abstract",
           "map_final", "wss95_final", "tnr95_final", "r10_final", "reviews_final"]
vm = {}
for r in map(json.loads, open(R / "val_metrics.jsonl")):
    vm[r["step"]] = {"step": r["step"], "epoch": epoch_at(r["step"]), **{k: r[k] for k in METRICS}}
with open(R / "val_metrics.jsonl", "w") as f:
    for s in sorted(vm):
        f.write(json.dumps(vm[s]) + "\n")

a = json.loads((R / "args.json").read_text())
cfg_src = json.loads((D / "config.json").read_text())
build = json.loads((ROOT / "data/processed/training/requests" / cfg_src["requests"] / "config.json").read_text())
model_cfg = Path(args.model).resolve()
done = [r for r in log if r.get("event") == "done"]
total = done[-1]["steps"] if done else steps[-1]["step"]
(R / "run_config.json").write_text(json.dumps({
    "model": model_cfg.parent.parent.name.removeprefix("models--").replace("--", "/"), "revision": model_cfg.name, "requests": cfg_src["requests"], "build_config": build,
    "layout": cfg_src.get("layout"), "trainer": "OneJev train.sft @ 9bacd38 (external/OneJev)",
    "max_seq_length": a["max_len"], "lora_r": a["lora_r"], "lora_alpha": a["lora_alpha"], "lora_dropout": a["lora_dropout"],
    "lr": a["lr"], "head_lr": None, "loss": f"cross-entropy + {a['brier_weight']} x Brier over the A/B slots",
    "schedule": f"cosine over {total} steps, warmup {a['warmup_frac']} of the steps",
    "save_checkpoints": True, "distillation": ({"target": cfg_src["target"], "teacher_scores": cfg_src["teacher_scores"]}
                                                if "teacher_scores" in cfg_src else None), "state_order": "review first (review = state, record = question)",
    "max_steps": total, "schedule_steps": total, "eval_steps": sorted(vm), "batch": f"<= {a['batch_tokens']} tokens / "
    f"{a['max_rows']} rows per micro-batch", "accum": f"steps of >= {a['accum_rows']} rows",
    "train_requests": n_train, "epochs_at_max_steps": epoch_at(total), "seed": a["seed"], "gpu": f"physical GPU {os.environ.get('CUDA_VISIBLE_DEVICES', '0')}",
    "augment": a["augment"], "weight_decay": a["weight_decay"]}, indent=2))
(R / "pip_freeze.txt").write_text(subprocess.run([sys.executable, "-m", "pip", "freeze"], capture_output=True,
                                                   text=True).stdout)
print("wrote train_log.jsonl, run_config.json, pip_freeze.txt; val_metrics steps", sorted(vm))
