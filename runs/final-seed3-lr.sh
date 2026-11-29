#!/bin/bash
# User, 2026-11-26: seed 3 of the 0.8B final recipe and the stage-1 learning-rate ablation (1e-4 instead of 2e-4,
# everything else unchanged), on both GPUs in parallel. The ablation runs 3 seeds (recipe: compare run sets by the
# mean over 3 seeds). GPU 0: seed 3, then lr seed 2. GPU 1: lr seed 1, then lr seed 3.
set -uo pipefail
cd "$(dirname "$0")/.."
ROOT=$PWD; LOG=runs/final-retrain.log
log() { echo "$(date '+%F %T') $1" >> $LOG; }
export SCREENER_DATA=$ROOT/data/release SCREENER_RUNS=$ROOT/runs/final ONEJEV=$ROOT/external/OneJev
pm() { local gpu=$1 tag=$2 nb=$3; shift 3
  (cd release/notebooks && $ROOT/.venv/bin/papermill -k python3 "$nb" "$SCREENER_RUNS/notebooks/${nb%.ipynb}_$tag.ipynb" \
     -p gpu "$gpu" "$@" > "$SCREENER_RUNS/notebooks/$tag.log" 2>&1) && log "$tag done" || { log "$tag FAILED"; return 1; }; }
log "seed 3 + stage-1 lr 1e-4 ablation start"
{ pm 0 0.8B_seed3 2_train.ipynb -p size 0.8B -p seed 3
  pm 0 0.8B_lr1e-4_seed2 2_train.ipynb -p size 0.8B -p seed 2 -p stage1_lr 1e-4; } &
{ pm 1 0.8B_lr1e-4_seed1 2_train.ipynb -p size 0.8B -p seed 1 -p stage1_lr 1e-4
  pm 1 0.8B_lr1e-4_seed3 2_train.ipynb -p size 0.8B -p seed 3 -p stage1_lr 1e-4; } &
wait
log "seed 3 + lr ablation done"
