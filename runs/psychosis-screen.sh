#!/bin/bash
# Psychosis register search (FINDINGS 32; search of 2026-11-24) screened with the final models (user, 2026-12-01: both
# models, expert judgement of strong disagreements). Rows: scripts/psychosis_rows.py (top 200k of the dense search,
# frozen GEPA criteria). Scorer scripts/score_vllm.py unchanged. One seed per model (user, 2026-12-01; the 2026-11-24
# screen also used one model): 0.8B seed 1, then 9B seed 1, GPU 0 (GPU 1: title ablation). Splits with scores are
# skipped, so a restart continues. Pilot 2026-12-01: 500 records, 206 rec/s (0.8B). Output: runs/final/<run>/vllm_psychosis/psychosis_<i>_scores.jsonl
#   setsid nohup bash runs/psychosis-screen.sh > runs/psychosis-screen.nohup 2>&1 &     log: runs/psychosis-screen.log
set -uo pipefail
cd "$(dirname "$0")/.."
ROOT=$PWD; LOG=runs/psychosis-screen.log; GPU=${GPU:-0}
log() { echo "$(date -u '+%F %T') UTC $1" >> $LOG; }
export SCREENER_DATA=$ROOT/data/psychosis SCREENER_RUNS=$ROOT/runs/final ONEJEV=$ROOT/external/OneJev
export CUDA_DEVICE_ORDER=PCI_BUS_ID CUDA_VISIBLE_DEVICES=$GPU
until [ -z "$(nvidia-smi -i $GPU --query-compute-apps=pid --format=csv,noheader)" ]; do sleep 60; done
SPLITS="psychosis_0 psychosis_1 psychosis_2 psychosis_3"
for run in 0.8B_cochrane_lr0.0001_dta_cont_seed1 9B_cochrane_lr0.0001_dta_cont_seed1; do
  log "start $run"
  ~/.venvs/vllm/bin/python scripts/score_vllm.py $run --splits $SPLITS --tag _psychosis >> runs/psychosis-screen.$run.log 2>&1 \
    && log "$run done" || log "$run FAILED (runs/psychosis-screen.$run.log)"
done
log "all done"
