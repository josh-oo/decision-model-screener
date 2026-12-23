#!/bin/bash
# 9B dense row with the continued-adapter model (user, 2026-11-30: K = 50k only; the 100k robustness paragraph keeps the
# old model's numbers). 9B_cochrane_lr0.0001_dta_cont_seed1 on the top 50k of the 20 test reviews (same rows as the 0.8B,
# data/dense/rows/benchmark, frozen K), scored once; threshold from the val rule (scripts/dense_threshold_rule.py),
# which needs only the Boolean val scores. Scorer scripts/score_vllm.py unchanged.
# Lanes: GPU 1 after runs/dense-cont.sh ("all done"); GPU 0 after runs/reranker-large.sh ("all done"). Each lane takes
# the next unscored review (mkdir lock), so the lanes share the work whenever each GPU frees up. ~1M records, ~35 rec/s/GPU.
# Output: runs/final/9B_cochrane_lr0.0001_dta_cont_seed1/vllm_dense/
#   setsid nohup bash runs/dense-9b-cont.sh > runs/dense-9b-cont.nohup 2>&1 &      log: runs/dense-9b-cont.log
set -uo pipefail
cd "$(dirname "$0")/.."
ROOT=$PWD; LOG=runs/dense-9b-cont.log; RUN=9B_cochrane_lr0.0001_dta_cont_seed1; LOCK=runs/dense-9b-cont.locks
log() { echo "$(date '+%F %T') $1" >> $LOG; }
export SCREENER_DATA=$ROOT/data/dense SCREENER_RUNS=$ROOT/runs/final ONEJEV=$ROOT/external/OneJev
export CUDA_DEVICE_ORDER=PCI_BUS_ID
mkdir -p $LOCK
SPLITS=($(ls data/dense/rows/benchmark/ | grep '^dense_test_' | grep -v meta | sed 's/\.jsonl$//' | sort))
lane() { local gpu=$1 wait_log=$2
  until grep -q "all done" $wait_log 2>/dev/null && [ -z "$(nvidia-smi -i $gpu --query-compute-apps=pid --format=csv,noheader)" ]; do sleep 120; done
  log "lane GPU $gpu start"
  for s in "${SPLITS[@]}"; do
    mkdir $LOCK/$s 2>/dev/null || continue
    CUDA_VISIBLE_DEVICES=$gpu ~/.venvs/vllm/bin/python scripts/score_vllm.py $RUN --splits $s --tag _dense \
      >> runs/dense-9b-cont.gpu$gpu.log 2>&1 && log "$s done (GPU $gpu)" || log "$s FAILED (GPU $gpu)"
  done
  log "lane GPU $gpu done"
}
log "queued (${#SPLITS[@]} test reviews)"
lane 1 runs/dense-cont.log & lane 0 runs/reranker_ft/logs/large.log & wait
log "all done"
