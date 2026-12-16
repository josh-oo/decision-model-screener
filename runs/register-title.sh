#!/bin/bash
# Expert lists without HyDE (user, 2026-12-16): PicoJev-0.8B seed 1 and PicoJev-9B on the 36,622 candidates of the
# one-sentence query that are not HyDE candidates (scripts/register_title.py rows -> data/register_title/). Scorer
# scripts/score_vllm.py unchanged; one GPU, the two models one after the other (about 5 + 25 min).
# Waits for runs/dense-title.sh (it holds both GPUs and leaves them empty for seconds between its models).
# Output: runs/final/<run>/vllm_register_title/register_scores.jsonl, then scripts/register_title.py report
#   setsid nohup bash runs/register-title.sh > runs/register-title.nohup 2>&1 &      log: runs/register-title.log
set -uo pipefail
cd "$(dirname "$0")/.."
ROOT=$PWD; LOG=runs/register-title.log; GPU=${GPU:-1}
log() { echo "$(date '+%F %T') $1" >> $LOG; }
export SCREENER_DATA=$ROOT/data/register_title SCREENER_RUNS=$ROOT/runs/final ONEJEV=$ROOT/external/OneJev
export CUDA_DEVICE_ORDER=PCI_BUS_ID
log "queued (GPU $GPU)"
# NOWAIT=1: do not wait for dense-title.sh (its lane on this GPU is paused with kill -STOP and resumed afterwards)
[ -n "${NOWAIT:-}" ] || while pgrep -f "bash runs/dense-title.sh" > /dev/null; do sleep 60; done
until [ -z "$(nvidia-smi -i $GPU --query-compute-apps=pid --format=csv,noheader)" ]; do sleep 10; done
for run in 0.8B_cochrane_lr0.0001_dta_cont_seed1 9B_cochrane_lr0.0001_dta_cont_seed1; do
  log "$run start"
  CUDA_VISIBLE_DEVICES=$GPU ~/.venvs/vllm/bin/python scripts/score_vllm.py $run --splits register --tag _register_title \
    >> runs/register-title.gpu.log 2>&1 && log "$run done" || log "$run FAILED"
done
.venv/bin/python scripts/register_title.py report > runs/register-title.report.json 2>> runs/register-title.gpu.log \
  && log "report done" || log "report FAILED"
log "all done"
