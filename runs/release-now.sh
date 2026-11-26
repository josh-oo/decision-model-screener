#!/bin/bash
# Release code (release/notebooks), first runs, started 2026-11-24 evening. Both GPUs, one lane each.
#   lane 0: 0.8B, Cochrane + distillation from the existing 9B teacher (entry 25: SYNERGY+ + Cochrane stage 1, step 423,
#           DTA stage 2; its scores of the stage-1 rows from entry 28) -> DTA stage 2, seeds 1-3. Open question 34:
#           do distillation and DTA stage 2 add up? Compare with B (Cochrane -> DTA, entry 29). ~3 x 2.7 h.
#   lane 1: 4B, Cochrane -> DTA, seed 1: the 4B without distillation, for the ladder. ~10.5 h.
#   GPU=0 bash runs/release-now.sh 0      GPU=1 bash runs/release-now.sh 1
# Code from release/, everything it writes outside it: rows in data/release/, runs in runs/<size>_<stage-1 data>[_dta]_seed<k>/,
# executed notebooks in runs/notebooks/, log runs/release-now.log
set -euo pipefail
cd "$(dirname "$0")/.."
export SCREENER_RUNS=$PWD/runs SCREENER_DATA=$PWD/data/release ONEJEV=$PWD/external/OneJev
GPU=${GPU:-$1}
LOG=runs/release-now.log
mkdir -p runs/notebooks
log() { echo "$(date '+%F %T') lane $1: $2" >> $LOG; }
pm() {  # notebook tag papermill-args...
  local nb=$1 tag=$2; shift 2
  (cd release/notebooks && ../../.venv/bin/papermill -k python3 "$nb" "../../runs/notebooks/${nb%.ipynb}_$tag.ipynb" \
     -p gpu "$GPU" "$@" > "../../runs/notebooks/${nb%.ipynb}_$tag.log" 2>&1)
}
[ -f data/release/rows/cochrane_kd-9b-synergy/train.jsonl ] || { echo "run release/notebooks/1_data and 3_distill first"; exit 1; }

case $1 in
  0) for s in 1 2 3; do
       log 0 "0.8B kd-9b-synergy seed $s start"
       pm 2_train.ipynb 0.8B_kd-9b-synergy_seed$s -p size 0.8B -p seed $s -p stage1 cochrane_kd-9b-synergy \
         && log 0 "seed $s done" || { log 0 "seed $s FAILED"; exit 1; }
     done ;;
  1) log 1 "4B cochrane seed 1 start"
     pm 2_train.ipynb 4B_seed1 -p size 4B -p seed 1 && log 1 "done" || { log 1 "FAILED"; exit 1; } ;;
esac
