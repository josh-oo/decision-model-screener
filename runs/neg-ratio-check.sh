#!/bin/bash
# Stage-2 negative ratio check (development, 2026-11-25; user): 1 exclude per include instead of 3.
# One factor: the stage-2 rows are a nested subset of the 3:1 rows the release runs 0.8B_cochrane_dta_seed{1,2,3} were
# trained on (data/release/rows/dta, 8,420 rows, 24 Nov) -> data/dev/rows/dta_1to1 (4,390 rows, 2,195 includes;
# scripts/subsample_negatives.py --ratio 1 --seed 0). Same start models (runs/0.8B_cochrane_seed{s}/merged/adapter),
# same release code and hyperparameters (lr 1e-4, warmup 10%, 1 epoch), same seeds; fewer rows, so fewer steps.
# Waits until a GPU has no compute process (the pyramid-queue4 lanes end after their current 9B / 4B jobs), runs a
# 5-step pilot on 256 val records, then seeds 1-3, then the paired comparison against the 3:1 runs.
#   setsid nohup bash runs/neg-ratio-check.sh > runs/neg-ratio-check.nohup 2>&1 &      log: runs/neg-ratio-check.log
set -euo pipefail
cd "$(dirname "$0")/.."
ROOT=$PWD
export SCREENER_RUNS=$ROOT/runs/dev SCREENER_DATA=$ROOT/data/dev ONEJEV=$ROOT/external/OneJev
LOG=runs/neg-ratio-check.log
log() { echo "$(date '+%F %T') $1" >> $LOG; }

free_gpu() { for g in 0 1; do [ -z "$(nvidia-smi -i $g --query-compute-apps=pid --format=csv,noheader)" ] && { echo $g; return; }; done; }
log "waiting for a free GPU"
while [ -z "$(free_gpu)" ]; do sleep 300; done
sleep 120  # let a just-finished queue settle; re-check
while [ -z "$(free_gpu)" ]; do sleep 300; done
GPU=$(free_gpu)
log "GPU $GPU free, starting"

train() {  # seed pilot(True/False)
  (cd release/notebooks && CUDA_DEVICE_ORDER=PCI_BUS_ID CUDA_VISIBLE_DEVICES=$GPU PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True \
    $ROOT/.venv/bin/python - "$1" "$2" "$ROOT" <<'PY'
import sys
sys.path.insert(0, "..")
from screener import model
seed, pilot, root = int(sys.argv[1]), sys.argv[2] == "True", sys.argv[3]
recipe = dict(seed=seed, gradient_checkpointing=False) | (dict(max_steps=5, val_limit=256) if pilot else {})
name = f"0.8B_cochrane_dta1to1_seed{seed}" + ("_pilot" if pilot else "")
start = f"{root}/runs/0.8B_cochrane_seed{seed}/merged/adapter"
print(model.train(name, start, "dta_1to1", lr=1e-4, warmup_frac=0.1, **recipe))
PY
  )
}

log "pilot start"
train 1 True >> runs/neg-ratio-check.pilot.out 2>&1 && log "pilot done" || { log "pilot FAILED"; exit 1; }
for s in 1 2 3; do
  log "seed $s start"
  train $s False > runs/neg-ratio-check.seed$s.out 2>&1 && log "seed $s done" || { log "seed $s FAILED"; exit 1; }
done
.venv/bin/python scripts/compare_run_sets.py --a 'dev/0.8B_cochrane_dta1to1_seed{s}' --b '0.8B_cochrane_dta_seed{s}' \
  > runs/neg-ratio-check.compare.txt 2>&1 && log "comparison written: runs/neg-ratio-check.compare.txt" || log "comparison FAILED"
