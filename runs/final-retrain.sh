#!/bin/bash
# Final retrain (user, 2026-11-26): release code, final data (stage 1 v2: 4,980 reviews / 166,609 rows; stage 2: 71
# DTA topics, 1:1, 14,238 rows), stage-1 warmup 3%. Runs in runs/final (separate from the earlier runs of the same
# names). Two GPUs:
#   lane 0 (GPU 0): 9B seed 1 -> no-pretraining ablation (0.8B, stage 2 at 1:3, seeds 1-3)
#   lane 1 (GPU 1): 0.8B seeds 1-3 -> 1:3 ablation (0.8B, seeds 1-3, reuses the stage-1 runs) -> 4B seed 1
# Then 3_evaluate (val comparisons). Test is not scored here.
#   setsid nohup bash runs/final-retrain.sh > runs/final-retrain.nohup 2>&1 &      log: runs/final-retrain.log
set -uo pipefail
cd "$(dirname "$0")/.."
ROOT=$PWD; LOG=runs/final-retrain.log
log() { echo "$(date '+%F %T') $1" >> $LOG; }
export SCREENER_DATA=$ROOT/data/release SCREENER_RUNS=$ROOT/runs/final ONEJEV=$ROOT/external/OneJev
mkdir -p runs/final/notebooks
pm() { local gpu=$1 tag=$2 nb=$3; shift 3
  (cd release/notebooks && $ROOT/.venv/bin/papermill -k python3 "$nb" "$SCREENER_RUNS/notebooks/${nb%.ipynb}_$tag.ipynb" \
     -p gpu "$gpu" "$@" > "$SCREENER_RUNS/notebooks/$tag.log" 2>&1) && log "$tag done" || { log "$tag FAILED"; return 1; }; }

while pgrep -f "papermill.*1_data.ipynb" > /dev/null; do sleep 30; done
grep -q "Traceback\|Error" runs/final-1data.log && { log "1_data FAILED, see runs/final-1data.log"; exit 1; }
log "1_data done"
pm 0 pilot_0.8B 2_train.ipynb -p size 0.8B -p seed 1 -p pilot True || exit 1
pm 1 pilot_nopretrain 2_train.ipynb -p size 0.8B -p seed 1 -p pilot True -y "stage1: null" -p stage2 dta_1to3 || exit 1

lane0() {
  pm 0 9B_seed1 2_train.ipynb -p size 9B -p seed 1 -p save_every 352
  for s in 1 2 3; do pm 0 0.8B_nopretrain_seed$s 2_train.ipynb -p size 0.8B -p seed $s -y "stage1: null" -p stage2 dta_1to3; done
}
lane1() {
  for s in 1 2 3; do pm 1 0.8B_seed$s 2_train.ipynb -p size 0.8B -p seed $s; done
  for s in 1 2 3; do pm 1 0.8B_1to3_seed$s 2_train.ipynb -p size 0.8B -p seed $s -p stage2 dta_1to3; done
  pm 1 4B_seed1 2_train.ipynb -p size 4B -p seed 1
}
lane0 & P0=$!; lane1 & P1=$!; wait $P0 $P1
pm 0 evaluate_val 3_evaluate.ipynb
log "all done"
