#!/bin/bash
# Replaces runs/pyramid-queue.sh (2026-11-24 23:20, user: "start the 9B after the download and the GPU runs are finished").
# Release code (release/notebooks/2_train.ipynb), fp32 readout, criteria input (decision 2026-11-24).
#   lane 0 (GPU 0): 0.8B distillation -> DTA, seed 2; then, once the 9B download (runs/download-onejev9b.sh), the
#                   0.8B seed 3 and the fp32 rescoring have finished: 9B Cochrane -> DTA, seed 1 (~17 h).
#   lane 1 (GPU 1): 0.8B distillation -> DTA, seed 3; then 4B Cochrane -> DTA, seed 1 (~10.5 h).
#   lane r (GPU 1, alongside lane 1): fp32 rescoring of every saved slot run of entries 21-29 (FINDINGS entry 30).
#   bash runs/pyramid-queue2.sh 0 | 1 | r        log: runs/pyramid-queue.log
set -euo pipefail
cd "$(dirname "$0")/.."
export SCREENER_RUNS=$PWD/runs SCREENER_DATA=$PWD/data/release ONEJEV=$PWD/external/OneJev
LOG=runs/pyramid-queue.log
mkdir -p runs/notebooks runs/rescore-fp32
log() { echo "$(date '+%F %T') lane $1: $2" >> $LOG; }
pm() {  # gpu notebook tag papermill-args...
  local gpu=$1 nb=$2 tag=$3; shift 3
  (cd release/notebooks && ../../.venv/bin/papermill -k python3 "$nb" "../../runs/notebooks/${nb%.ipynb}_$tag.ipynb" \
     -p gpu "$gpu" "$@" > "../../runs/notebooks/${nb%.ipynb}_$tag.log" 2>&1)
}
kd() {  # gpu seed
  log $1 "0.8B kd-9b-synergy seed $2 start"
  pm $1 2_train.ipynb 0.8B_kd-9b-synergy_seed$2 -p size 0.8B -p seed $2 -p stage1 cochrane_kd-9b-synergy \
    && log $1 "kd seed $2 done" || { log $1 "kd seed $2 FAILED"; exit 1; }
}
# wait for the first fp32 rescoring (8 runs) to finish
while pgrep -f "python scripts/rescore_fp32.py --gpu" >/dev/null; do sleep 60; done

case $1 in
  0) kd 0 2
     while pgrep -f download-onejev9b.sh >/dev/null || pgrep -f "2_train_0.8B_kd" >/dev/null \
           || pgrep -f "rescore_fp32.py" >/dev/null; do sleep 60; done
     log 0 "9B cochrane seed 1 start"
     pm 0 2_train.ipynb 9B_seed1 -p size 9B -p seed 1 && log 0 "9B done" || { log 0 "9B FAILED"; exit 1; } ;;
  1) kd 1 3
     log 1 "4B cochrane seed 1 start"
     pm 1 2_train.ipynb 4B_seed1 -p size 4B -p seed 1 && log 1 "4B done" || { log 1 "4B FAILED"; exit 1; } ;;
  r) runs=()
     for d in runs/*/; do
       n=$(basename "$d")
       case $n in Qwen3.5*|laya*|_*) continue ;; esac
       [ -d "$d/val_scores" ] && [ -d "$d/adapter" ] && [ -f "$d/args.json" ] && [ ! -d "$d/val_scores_fp32" ] && runs+=("$n")
     done
     log r "rescoring ${#runs[@]} runs"
     .venv/bin/python scripts/rescore_fp32.py --gpu 1 --runs "${runs[@]}" > runs/rescore-fp32/all.log 2>&1 \
       && log r "rescoring done" || { log r "rescoring FAILED"; exit 1; } ;;
esac
