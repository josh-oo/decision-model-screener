#!/bin/bash
# New teacher and students on the final recipe (Cochrane -> DTA, no SYNERGY+; decision 2026-11-24, open questions 33-34).
# Needs OneJev-9B in the HF cache (runs/release-night-downloads.sh). Ask before starting: ~1.5 days of GPU time.
#   GPU=0 bash runs/release-9b-teacher.sh teacher    9B stage 1 (~13 h, adapters every 352 steps = 0.2 epoch) + DTA
#                                                    stage 2 (~2.5 h), then its scores of the stage-1 rows (~9 h)
#   GPU=0 bash runs/release-9b-teacher.sh students   0.8B students, seeds 1-3 (~8 h)
#   GPU=1 bash runs/release-9b-teacher.sh student4b  4B student, seed 1 (~10.5 h)
# Log: runs/release-9b-teacher.log
set -euo pipefail
cd "$(dirname "$0")/.."
export SCREENER_RUNS=$PWD/runs SCREENER_DATA=$PWD/data/release ONEJEV=$PWD/external/OneJev
GPU=${GPU:-0}
LOG=runs/release-9b-teacher.log
mkdir -p runs/notebooks
log() { echo "$(date '+%F %T') $*" >> $LOG; }
pm() {
  local nb=$1 tag=$2; shift 2
  (cd release/notebooks && ../../.venv/bin/papermill -k python3 "$nb" "../../runs/notebooks/${nb%.ipynb}_$tag.ipynb" \
     -p gpu "$GPU" "$@" > "../../runs/notebooks/${nb%.ipynb}_$tag.log" 2>&1)
}
step() { local name=$1; shift; log "$name: start (GPU $GPU)"; "$@" && log "$name: done" || { log "$name: FAILED"; exit 1; }; }

case $1 in
  teacher)
    ls ~/.cache/huggingface/hub/models--OmniJev--OneJev-9B/snapshots/da3299f5c93868150ef4aecaf278098f0c3bd448/*.safetensors \
      > /dev/null || { echo "OneJev-9B missing"; exit 1; }
    step "9B Cochrane -> DTA" pm 2_train.ipynb 9B_seed1 -p size 9B -p seed 1 -p save_every 352
    step "9B teacher scores + targets" pm 3_distill.ipynb 9B -p teacher 9B_cochrane_dta_seed1 -p out cochrane_kd ;;
  students)
    for s in 1 2 3; do step "0.8B student seed $s" pm 2_train.ipynb 0.8B_kd_seed$s -p size 0.8B -p seed $s -p stage1 cochrane_kd; done ;;
  student4b)
    step "4B student seed 1" pm 2_train.ipynb 4B_kd_seed1 -p size 4B -p seed 1 -p stage1 cochrane_kd ;;
esac
