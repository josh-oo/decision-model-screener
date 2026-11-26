#!/bin/bash
# Queue after the fp32 fix (started 2026-11-24 night). Release code (release/notebooks/2_train.ipynb), fp32 readout.
#   lane 0 (GPU 0): 9B Cochrane -> DTA, seed 1. Top of the size pyramid and/or the new teacher (open question 33:
#                   does the Cochrane -> DTA data decision of entry 29 hold at 9B?). ~15 h.
#   lane 1 (GPU 1): 0.8B distillation (existing 9B teacher, entry 25) -> DTA, seeds 2-3 (open question 34; seed 1 done),
#                   then 4B Cochrane -> DTA, seed 1 (needed with or without distillation). ~4 h + ~10.5 h.
#   lane r (GPU 1, alongside lane 1): fp32 rescoring of every saved slot run of entries 21-29 (FINDINGS entry 30).
#   bash runs/pyramid-queue.sh 0 | 1 | r        log: runs/pyramid-queue.log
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
# wait for the first fp32 rescoring (8 runs) to finish
while pgrep -f "python scripts/rescore_fp32.py --gpu" >/dev/null; do sleep 60; done

case $1 in
  0) log 0 "9B cochrane seed 1 start"
     pm 0 2_train.ipynb 9B_seed1 -p size 9B -p seed 1 && log 0 "9B done" || { log 0 "9B FAILED"; exit 1; } ;;
  1) for s in 2 3; do
       log 1 "0.8B kd-9b-synergy seed $s start"
       pm 1 2_train.ipynb 0.8B_kd-9b-synergy_seed$s -p size 0.8B -p seed $s -p stage1 cochrane_kd-9b-synergy \
         && log 1 "kd seed $s done" || { log 1 "kd seed $s FAILED"; exit 1; }
     done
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
