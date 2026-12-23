#!/bin/bash
# Test scoring of the frozen review-title models (user, 2026-12-02): runs/title/<size>_cochrane_lr0.0001_dta_cont_seed<s>,
# 0.8B seeds 1-3 and 4B seed 1, last checkpoint of each stage, input = review title + criteria (data/release_title, same
# records as data/release). Once per frozen model, as runs/test-final.sh: the 20 Intervention test reviews (test) and
# the other 11 (test_other); val already scored. Scorer scripts/score_vllm.py, same settings as the main models.
# The main-approach decision (title or not) stays on val; these test scores are reported, not used to choose.
# GPU 1: 4B; GPU 0: 0.8B seeds 1-3 (one model per GPU, clean timings).
#   setsid nohup bash runs/title-test.sh > runs/title/logs/test.nohup 2>&1 &   log: runs/title/logs/title-ablation.log
set -uo pipefail
cd "$(dirname "$0")/.."
ROOT=$PWD; LOG=runs/title/logs/title-ablation.log
log() { echo "$(date -u '+%F %T') UTC $1 (runs/title-test.sh)" >> $LOG; }
export SCREENER_DATA=$ROOT/data/release_title SCREENER_RUNS=$ROOT/runs/title ONEJEV=$ROOT/external/OneJev HF_HUB_OFFLINE=1
export CUDA_DEVICE_ORDER=PCI_BUS_ID
score() { local gpu=$1 run=$2
  until [ -z "$(nvidia-smi -i $gpu --query-compute-apps=pid --format=csv,noheader)" ]; do sleep 60; done
  log "test scoring $run (GPU $gpu)"
  CUDA_VISIBLE_DEVICES=$gpu ~/.venvs/vllm/bin/python scripts/score_vllm.py $run --splits test test_other \
    > runs/title/logs/test_$run.log 2>&1 && log "test scoring $run done" || log "test scoring $run FAILED"
}
score 1 4B_cochrane_lr0.0001_dta_cont_seed1 &
{ for s in 1 2 3; do score 0 0.8B_cochrane_lr0.0001_dta_cont_seed$s; done; } &
wait
log "test scoring all done"
