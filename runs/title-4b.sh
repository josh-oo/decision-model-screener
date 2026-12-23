#!/bin/bash
# Title ablation at 4B (user, 2026-12-01): review title + criteria (data/release_title), otherwise the 4B recipe of
# runs/final/4B_cochrane_lr0.0001_{seed1,dta_cont_seed1} (stage 1 Cochrane lr 1e-4, warmup 3%, eval every 441, gradient
# checkpointing; stage 2 DTA continued adapter, lr 1e-4, warmup 10%). Seed 1 only (as the existing 4B). Val only.
# GPU 1; 5-step pilot first. About 18.5 h.   setsid nohup bash runs/title-4b.sh > runs/title/logs/4b.nohup 2>&1 &
set -uo pipefail
cd "$(dirname "$0")/.."
ROOT=$PWD; GPU=${GPU:-1}; s=1; LOG=runs/title/logs/title-ablation.log
log() { echo "$(date -u '+%F %T') UTC 4B $1 (GPU $GPU, runs/title-4b.sh)" >> $LOG; }
export SCREENER_DATA=$ROOT/data/release_title SCREENER_RUNS=$ROOT/runs/title ONEJEV=$ROOT/external/OneJev HF_HUB_OFFLINE=1
export CUDA_DEVICE_ORDER=PCI_BUS_ID PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True CUDA_VISIBLE_DEVICES=$GPU
until [ -z "$(nvidia-smi -i $GPU --query-compute-apps=pid --format=csv,noheader)" ]; do sleep 60; done
stage1() { # $1 = "pilot" or ""
  .venv/bin/python - "$s" "$1" <<'PY'
import sys
sys.path.insert(0, "release")
from screener import model
seed, extra = int(sys.argv[1]), sys.argv[2]
kw = dict(max_steps=5, val_limit=256) if extra == "pilot" else {}
name = f"4B_cochrane_lr0.0001_seed{seed}" + ("_pilot" if extra == "pilot" else "")
print(model.train(name, model.base_model("4B"), "cochrane", lr=1e-4, warmup_frac=0.03, save_every=100_000,
                  eval_every=441, seed=seed, gradient_checkpointing=True, **kw))
PY
}
log "pilot stage 1 (5 steps, 256 val records)"
stage1 pilot > runs/title/logs/4b_pilot.log 2>&1 || { log "pilot FAILED"; exit 1; }
log "pilot done; seed $s stage 1"
stage1 "" > runs/title/logs/4b_stage1_seed$s.log 2>&1 || { log "seed $s stage 1 FAILED"; exit 1; }
log "seed $s stage 2"
.venv/bin/python scripts/stage2_continued.py --size 4B --seed $s > runs/title/logs/4b_stage2_seed$s.log 2>&1 \
  || { log "seed $s stage 2 FAILED"; exit 1; }
log "seed $s vLLM val"
~/.venvs/vllm/bin/python scripts/score_vllm.py 4B_cochrane_lr0.0001_dta_cont_seed$s --splits val >> runs/title/logs/4b_stage2_seed$s.log 2>&1 \
  && log "seed $s done" || log "seed $s vLLM val FAILED"
