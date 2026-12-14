#!/bin/bash
# Rerun of the 9B lane of runs/register-picojev.sh (first attempt stopped by SIGTERM 2026-12-14 14:31 UTC).
set -uo pipefail
cd "$(dirname "$0")/.."
ROOT=$PWD; LOG=runs/register-picojev.log
log() { echo "$(date '+%F %T') $1" >> $LOG; }
export SCREENER_DATA=$ROOT/data/register SCREENER_RUNS=$ROOT/runs/final ONEJEV=$ROOT/external/OneJev
export CUDA_DEVICE_ORDER=PCI_BUS_ID
run=9B_cochrane_lr0.0001_dta_cont_seed1
log "$run restart (GPU 1)"
CUDA_VISIBLE_DEVICES=1 ~/.venvs/vllm/bin/python scripts/score_vllm.py $run --splits register --tag _register \
  >> runs/register-picojev.gpu1.log 2>&1 && log "$run done" || log "$run FAILED"
