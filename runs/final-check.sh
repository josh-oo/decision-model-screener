#!/bin/bash
# Check run before the rest of the final retrain (user, 2026-11-26): 0.8B with the final recipe, seed 1 on GPU 0 and
# seed 2 on GPU 1 (both are runs of the final set). The 9B, 4B, seed 3 and the ablations start only after this is
# checked (runs/final-retrain-rest.sh).
set -uo pipefail
cd "$(dirname "$0")/.."
ROOT=$PWD; LOG=runs/final-retrain.log
log() { echo "$(date '+%F %T') $1" >> $LOG; }
export SCREENER_DATA=$ROOT/data/release SCREENER_RUNS=$ROOT/runs/final ONEJEV=$ROOT/external/OneJev
pm() { local gpu=$1 tag=$2 nb=$3; shift 3
  (cd release/notebooks && $ROOT/.venv/bin/papermill -k python3 "$nb" "$SCREENER_RUNS/notebooks/${nb%.ipynb}_$tag.ipynb" \
     -p gpu "$gpu" "$@" > "$SCREENER_RUNS/notebooks/$tag.log" 2>&1) && log "$tag done" || { log "$tag FAILED"; return 1; }; }
log "check: 0.8B seeds 1 and 2 start"
pm 0 0.8B_seed1 2_train.ipynb -p size 0.8B -p seed 1 &
pm 1 0.8B_seed2 2_train.ipynb -p size 0.8B -p seed 2 &
wait
log "check done"
