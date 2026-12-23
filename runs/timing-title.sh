#!/bin/bash
# Clean back-to-back timing of the 0.8B with and without the review title (user 2026-12-03: title 0.8B row in tab:main).
# The title models' test timings of 2026-12-02 ran next to the 4B scoring (seed 1: 110 rec/s on test vs 253 on val).
# Same scorer and settings (scripts/score_vllm.py), seeds 1-3 of both variants, one at a time on GPU 0, GPU 1 idle,
# test + test_other, written to runs/<final|title>/<run>/vllm_timing/ (scores kept only for the identity check; the
# reported scores stay those in vllm/). Frozen models; nothing is chosen with these test scores.
#   setsid nohup bash runs/timing-title.sh > runs/title/logs/timing.nohup 2>&1 &   log: runs/title/logs/timing.log
set -uo pipefail
cd "$(dirname "$0")/.."
ROOT=$PWD; LOG=runs/title/logs/timing.log; GPU=0
export ONEJEV=$ROOT/external/OneJev HF_HUB_OFFLINE=1 CUDA_DEVICE_ORDER=PCI_BUS_ID CUDA_VISIBLE_DEVICES=$GPU
log() { echo "$(date -u '+%F %T') UTC $1" >> $LOG; }
for g in 0 1; do until [ -z "$(nvidia-smi -i $g --query-compute-apps=pid --format=csv,noheader)" ]; do sleep 60; done; done
for s in 1 2 3; do
  for v in final title; do
    data=$ROOT/data/release; [ $v = title ] && data=$ROOT/data/release_title
    run=0.8B_cochrane_lr0.0001_dta_cont_seed$s
    log "time $v $run"
    SCREENER_DATA=$data SCREENER_RUNS=$ROOT/runs/$v ~/.venvs/vllm/bin/python scripts/score_vllm.py $run \
      --splits test test_other --tag _timing > runs/title/logs/timing_${v}_$s.log 2>&1 && log "done" || log "FAILED"
  done
done
log "all done"
