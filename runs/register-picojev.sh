#!/bin/bash
# Expert assessment rerun (user, 2026-12-14): PicoJev-0.8B seed 1 (GPU 0) and PicoJev-9B (GPU 1) on the top 50,000
# register candidates (scripts/register_picojev.py rows -> data/register/rows/benchmark/register.jsonl).
# Scorer scripts/score_vllm.py unchanged. Output: runs/final/<run>/vllm_register/register_scores.jsonl
#   setsid nohup bash runs/register-picojev.sh > runs/register-picojev.nohup 2>&1 &      log: runs/register-picojev.log
set -uo pipefail
cd "$(dirname "$0")/.."
ROOT=$PWD; LOG=runs/register-picojev.log
log() { echo "$(date '+%F %T') $1" >> $LOG; }
export SCREENER_DATA=$ROOT/data/register SCREENER_RUNS=$ROOT/runs/final ONEJEV=$ROOT/external/OneJev
export CUDA_DEVICE_ORDER=PCI_BUS_ID
lane() { local gpu=$1 run=$2
  log "$run start (GPU $gpu)"
  CUDA_VISIBLE_DEVICES=$gpu ~/.venvs/vllm/bin/python scripts/score_vllm.py $run --splits register --tag _register \
    >> runs/register-picojev.gpu$gpu.log 2>&1 && log "$run done" || log "$run FAILED"
}
lane 0 0.8B_cochrane_lr0.0001_dta_cont_seed1 & lane 1 9B_cochrane_lr0.0001_dta_cont_seed1 & wait
log "all done"
