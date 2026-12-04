#!/bin/bash
# Diagnostic for the title ablation (user, 2026-12-01): score-only, val only, the 3 criteria-only models
# runs/final/0.8B_cochrane_lr0.0001_dta_cont_seed{1,2,3} with (a) abbreviations written out in the criteria
# (data/release_abbrev, hand-written dictionary, scripts/expand_abbrev.py) and (b) the review title as a text line at
# the start of the criteria (data/release_titletext). Outputs runs/final/<run>/vllm_{abbrev,titletext}/val_scores.jsonl.
# GPU 0; first a 500-record pilot.   setsid nohup bash runs/abbrev-diag.sh > runs/abbrev-diag.nohup 2>&1 &
set -uo pipefail
cd "$(dirname "$0")/.."
ROOT=$PWD; LOG=runs/abbrev-diag.log
log() { echo "$(date -u '+%F %T') UTC $1" >> $LOG; }
export SCREENER_RUNS=$ROOT/runs/final ONEJEV=$ROOT/external/OneJev HF_HUB_OFFLINE=1
export CUDA_DEVICE_ORDER=PCI_BUS_ID CUDA_VISIBLE_DEVICES=${GPU:-0}
PY=~/.venvs/vllm/bin/python
log "pilot"
SCREENER_DATA=$ROOT/data/release_abbrev $PY scripts/score_vllm.py 0.8B_cochrane_lr0.0001_dta_cont_seed1 --splits val \
  --limit 500 --tag _abbrev_pilot > runs/abbrev-diag.pilot.log 2>&1 || { log "pilot FAILED"; exit 1; }
log "pilot done"
for s in 1 2 3; do for c in abbrev titletext; do
  run=0.8B_cochrane_lr0.0001_dta_cont_seed$s
  SCREENER_DATA=$ROOT/data/release_$c $PY scripts/score_vllm.py $run --splits val --tag _$c >> runs/abbrev-diag.$c.log 2>&1 \
    && log "$run $c done" || log "$run $c FAILED"
done; done
log "all done"
