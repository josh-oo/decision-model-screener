#!/bin/bash
# Test scoring of the frozen 9B review-title model (user, 2026-12-03), as runs/title-test.sh for 0.8B/4B:
# runs/title/9B_cochrane_lr0.0001_dta_cont_seed1, last checkpoint of each stage, input = review title + criteria
# (data/release_title). Once: the 20 Intervention test reviews (test) and the other 11 (test_other); val already
# scored. The title decision stays on val; these test scores are reported, not used to choose. GPU 1.
#   setsid nohup bash runs/title-test-9b.sh > runs/title/logs/test-9b.nohup 2>&1 &   log: runs/title/logs/title-ablation.log
set -uo pipefail
cd "$(dirname "$0")/.."
ROOT=$PWD; LOG=runs/title/logs/title-ablation.log; RUN=9B_cochrane_lr0.0001_dta_cont_seed1; GPU=1
log() { echo "$(date -u '+%F %T') UTC $1 (runs/title-test-9b.sh)" >> $LOG; }
export SCREENER_DATA=$ROOT/data/release_title SCREENER_RUNS=$ROOT/runs/title ONEJEV=$ROOT/external/OneJev HF_HUB_OFFLINE=1
export CUDA_DEVICE_ORDER=PCI_BUS_ID
until [ -z "$(nvidia-smi -i $GPU --query-compute-apps=pid --format=csv,noheader)" ]; do sleep 60; done
log "test scoring $RUN (GPU $GPU)"
CUDA_VISIBLE_DEVICES=$GPU ~/.venvs/vllm/bin/python scripts/score_vllm.py $RUN --splits test test_other \
  > runs/title/logs/test_$RUN.log 2>&1 && log "test scoring $RUN done" || log "test scoring $RUN FAILED"
