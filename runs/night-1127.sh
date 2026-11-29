#!/bin/bash
# Night queue 2026-11-26/27 (user): starts each lane when its runs of runs/final-seed3-lr.sh are done.
#   GPU 1 (after 0.8B_lr1e-4_seed3): 9B, stage-1 lr 1e-4, seed 1 (stage 1 ~24 h, then stage 2 at lr 1e-4).
#   GPU 0 (after 0.8B_lr1e-4_seed2): stage-2 lr ablation on the 0.8B, 5e-5 instead of 1e-4, on the stage-1 lr 1e-4
#     models, seeds 1-3 (one factor; compare with 0.8B_cochrane_lr0.0001_dta_seed{1,2,3}); stage 1 is reused.
#     Then 4B, stage-1 lr 1e-4, seed 1 (~16 h + stage 2).
# 4B/9B stage 2 uses lr 1e-4; if the 0.8B ablation favours 5e-5, rerun only their stage 2 (stage 1 is reused).
#   setsid nohup bash runs/night-1127.sh > runs/night-1127.nohup 2>&1 &      log: runs/final-retrain.log
set -uo pipefail
cd "$(dirname "$0")/.."
ROOT=$PWD; LOG=runs/final-retrain.log
log() { echo "$(date '+%F %T') $1" >> $LOG; }
export SCREENER_DATA=$ROOT/data/release SCREENER_RUNS=$ROOT/runs/final ONEJEV=$ROOT/external/OneJev
pm() { local gpu=$1 tag=$2 nb=$3; shift 3
  (cd release/notebooks && $ROOT/.venv/bin/papermill -k python3 "$nb" "$SCREENER_RUNS/notebooks/${nb%.ipynb}_$tag.ipynb" \
     -p gpu "$gpu" "$@" > "$SCREENER_RUNS/notebooks/$tag.log" 2>&1) && log "$tag done" || { log "$tag FAILED"; return 1; }; }
wait_for() { while ! grep -qE "$1 (done|FAILED)" $LOG; do sleep 60; done; }

lane1() {
  wait_for 0.8B_lr1e-4_seed3
  pm 1 9B_lr1e-4_seed1 2_train.ipynb -p size 9B -p seed 1 -p stage1_lr 1e-4 -p save_every 352
}
lane0() {
  wait_for 0.8B_lr1e-4_seed2
  for s in 1 2 3; do
    pm 0 0.8B_lr1e-4_s2lr5e-5_seed$s 2_train.ipynb -p size 0.8B -p seed $s -p stage1_lr 1e-4 -p stage2_lr 5e-5
  done
  pm 0 4B_lr1e-4_seed1 2_train.ipynb -p size 4B -p seed 1 -p stage1_lr 1e-4 -p save_every 352
}
log "night queue start (waits for the lr 1e-4 runs)"
lane0 & lane1 & wait
log "night queue done"
