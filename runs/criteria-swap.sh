#!/bin/bash
# Criteria swap for the frozen PicoJev models (FINDINGS 82; reviewer 2026-12-14, user 2026-12-15): val only,
# score-only, state.review.criteria replaced by another val review's criteria (swap) or by an empty string (nocrit);
# scripts/criteria_swap.py build. Outputs runs/final/<run>/vllm_{swap,nocrit}/val_scores.jsonl.
# Two lanes: GPU 0 the three 0.8B seeds and the 4B, GPU 1 the 9B.
#   setsid nohup bash runs/criteria-swap.sh > runs/criteria-swap.nohup 2>&1 &
set -uo pipefail
cd "$(dirname "$0")/.."
ROOT=$PWD; LOG=runs/criteria-swap.log
log() { echo "$(date -u '+%F %T') UTC $1" >> $LOG; }
export SCREENER_RUNS=$ROOT/runs/final ONEJEV=$ROOT/external/OneJev HF_HUB_OFFLINE=1 CUDA_DEVICE_ORDER=PCI_BUS_ID
lane() {  # lane GPU run...
  local gpu=$1; shift
  for run in "$@"; do for c in swap nocrit; do
    CUDA_VISIBLE_DEVICES=$gpu SCREENER_DATA=$ROOT/data/release_$c ~/.venvs/vllm/bin/python scripts/score_vllm.py $run \
      --splits val --tag _$c >> runs/criteria-swap.gpu$gpu.log 2>&1 && log "$run $c done" || log "$run $c FAILED"
  done; done
}
log "start"
lane 0 0.8B_cochrane_lr0.0001_dta_cont_seed1 0.8B_cochrane_lr0.0001_dta_cont_seed2 0.8B_cochrane_lr0.0001_dta_cont_seed3 \
       4B_cochrane_lr0.0001_dta_cont_seed1 &
lane 1 9B_cochrane_lr0.0001_dta_cont_seed1 &
wait
log "all done"
