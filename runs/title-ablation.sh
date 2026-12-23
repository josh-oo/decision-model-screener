#!/bin/bash
# Input ablation "review title + criteria" vs criteria only (user, 2026-12-01). One factor: the review title is added
# to the review state before the criteria (scripts/add_review_title.py -> data/release_title). Everything else as the
# final 0.8B recipe (runs/final/0.8B_cochrane_lr0.0001_dta_cont_seed{1,2,3}): stage 1 Cochrane lr 1e-4, warmup 3%,
# eval every 441 steps; stage 2 DTA, continued adapter, lr 1e-4, warmup 10%; same seeds. Val only (test untouched).
# Runs go to runs/title/ (same run names as runs/final). GPU 1 only; first a 5-step pilot.
#   setsid nohup bash runs/title-ablation.sh > runs/title/logs/title-ablation.nohup 2>&1 &   log: runs/title/logs/title-ablation.log
set -uo pipefail
cd "$(dirname "$0")/.."
ROOT=$PWD; GPU=${GPU:-1}
mkdir -p runs/title; LOG=runs/title/logs/title-ablation.log
log() { echo "$(date -u '+%F %T') UTC $1" >> $LOG; }
export SCREENER_DATA=$ROOT/data/release_title SCREENER_RUNS=$ROOT/runs/title ONEJEV=$ROOT/external/OneJev HF_HUB_OFFLINE=1
export CUDA_DEVICE_ORDER=PCI_BUS_ID PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True CUDA_VISIBLE_DEVICES=$GPU
until [ -z "$(nvidia-smi -i $GPU --query-compute-apps=pid --format=csv,noheader)" ]; do sleep 60; done

stage1() { # $1 seed, $2 extra kwargs (pilot)
  .venv/bin/python - "$1" "$2" <<'EOF'
import sys
sys.path.insert(0, "release")
from screener import model
seed, extra = int(sys.argv[1]), sys.argv[2]
kw = dict(max_steps=5, val_limit=256) if extra == "pilot" else {}
name = f"0.8B_cochrane_lr0.0001_seed{seed}" + ("_pilot" if extra == "pilot" else "")
print(model.train(name, model.base_model("0.8B"), "cochrane", lr=1e-4, warmup_frac=0.03, save_every=100_000,
                  eval_every=441, seed=seed, gradient_checkpointing=False, **kw))
EOF
}

log "pilot stage 1 (5 steps, 256 val records)"
stage1 1 pilot > runs/title/logs/pilot.log 2>&1 || { log "pilot FAILED, see runs/title/logs/pilot.log"; exit 1; }
log "pilot done"

for s in 1 2 3; do
  log "seed $s stage 1"
  stage1 $s "" > runs/title/logs/stage1_seed$s.log 2>&1 || { log "seed $s stage 1 FAILED"; continue; }
  log "seed $s stage 2"
  .venv/bin/python scripts/stage2_continued.py --size 0.8B --seed $s > runs/title/logs/stage2_seed$s.log 2>&1 \
    || { log "seed $s stage 2 FAILED"; continue; }
  run=0.8B_cochrane_lr0.0001_dta_cont_seed$s
  log "seed $s vLLM val"
  ~/.venvs/vllm/bin/python scripts/score_vllm.py $run --splits val >> runs/title/logs/stage2_seed$s.log 2>&1 \
    && log "seed $s done" || log "seed $s vLLM val FAILED"
done
log "all done"
