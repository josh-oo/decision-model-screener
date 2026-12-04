#!/bin/bash
# TREC CT quick check before the full run (user, 2026-12-01): 2021 (development year) only, smallest models, seed 1.
# Scores are reused by runs/trec-ct.sh (it skips years already scored).
#   setsid nohup bash runs/trec-ct-check.sh > runs/trec-ct-check.nohup 2>&1 &      log: runs/trec-ct.log
set -uo pipefail
cd "$(dirname "$0")/.."
ROOT=$PWD; LOG=runs/trec-ct.log
log() { echo "$(date -u '+%F %T') UTC $1" >> $LOG; }
export SCREENER_DATA=$ROOT/data/release SCREENER_RUNS=$ROOT/runs/final ONEJEV=$ROOT/external/OneJev HF_HUB_OFFLINE=1
export CUDA_DEVICE_ORDER=PCI_BUS_ID CUDA_VISIBLE_DEVICES=0
PY=~/.venvs/vllm/bin/python
score() { local name=$3; log "start $name 2021 (check)"
          $PY scripts/score_trec_ct.py "$@" --years 2021 >> runs/trec-ct.$name.log 2>&1 && log "$name done" || log "$name FAILED"; }
score decision runs/final/base_0.8B_seed0 dec_base_0.8B
score decision runs/final/0.8B_cochrane_lr0.0001_dta_cont_seed1 dec_ft_0.8B_seed1
for task in relevant eligible; do
  score reranker data/models/Qwen3-Reranker-0.6B rr_zs_0.6B_$task --task $task
  score reranker runs/reranker_ft/qwen3-reranker-0.6b-ft_seed1/stage2cont/merged rr_ft_0.6B_seed1_$task --task $task
done
log "check done"
