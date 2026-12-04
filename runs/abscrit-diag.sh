#!/bin/bash
# Diagnostic (user, 2026-12-01): criteria-only models runs/final/0.8B_cochrane_lr0.0001_dta_cont_seed{1,2,3}, val only,
# score-only, with the review abstract's "Selection criteria" paragraph (A) in front of the full criteria, (B) instead
# of them (scripts/abstract_criteria.py). Outputs runs/final/<run>/vllm_abscrit_{front,only}/. GPU 0.
#   setsid nohup bash runs/abscrit-diag.sh > runs/abscrit-diag.nohup 2>&1 &
set -uo pipefail
cd "$(dirname "$0")/.."
ROOT=$PWD; LOG=runs/abscrit-diag.log
log() { echo "$(date -u '+%F %T') UTC $1" >> $LOG; }
export SCREENER_RUNS=$ROOT/runs/final ONEJEV=$ROOT/external/OneJev HF_HUB_OFFLINE=1
export CUDA_DEVICE_ORDER=PCI_BUS_ID CUDA_VISIBLE_DEVICES=${GPU:-0}
for s in 1 2 3; do for c in front only; do
  run=0.8B_cochrane_lr0.0001_dta_cont_seed$s
  SCREENER_DATA=$ROOT/data/release_abscrit_$c ~/.venvs/vllm/bin/python scripts/score_vllm.py $run --splits val \
    --tag _abscrit_$c >> runs/abscrit-diag.$c.log 2>&1 && log "$run $c done" || log "$run $c FAILED"
done; done
log "all done"
