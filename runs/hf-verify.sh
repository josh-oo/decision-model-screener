#!/bin/bash
# Check the uploaded HF adapters against the paper numbers (user, 2026-12-03, "tonight"): fresh download of
# josh-oo/screener-{0.8B,4B,9B} (own cache, force_download; download only 23:00-05:00 server time), merge onto the
# pinned OneJev base, vLLM scoring (scripts/score_vllm.py, same settings) of 3 test + 3 test_other reviews, compare
# with runs/final/<run>/vllm (the source of the paper tables). Frozen models; test scores are not used for any choice.
# GPU 0: 0.8B then 9B; GPU 1: 4B.   setsid nohup bash runs/hf-verify.sh > runs/hf_verify/nohup 2>&1 &
set -uo pipefail
cd "$(dirname "$0")/.."
ROOT=$PWD; mkdir -p runs/hf_verify; LOG=runs/hf_verify/log
log() { echo "$(date -u '+%F %T') UTC $1" >> $LOG; }
h=$(date -u +%H); h=$((10#$h))
while [ $h -ge 5 ] && [ $h -lt 23 ]; do sleep 300; h=$(date -u +%H); h=$((10#$h)); done
set -a; . ./.env; set +a
export ONEJEV=$ROOT/external/OneJev CUDA_DEVICE_ORDER=PCI_BUS_ID
log "download"; .venv/bin/python scripts/hf_verify.py download >> $LOG 2>&1 || { log "download FAILED"; exit 1; }
unset HF_TOKEN; export HF_HUB_OFFLINE=1
log "sample";   .venv/bin/python scripts/hf_verify.py sample >> $LOG 2>&1 || exit 1
log "merge";    .venv/bin/python scripts/hf_verify.py merge >> $LOG 2>&1 || { log "merge FAILED"; exit 1; }
score() { # $1 gpu, $2 size
  local run=$2_cochrane_lr0.0001_dta_cont_seed1
  until [ -z "$(nvidia-smi -i $1 --query-compute-apps=pid --format=csv,noheader)" ]; do sleep 60; done
  log "score $run (GPU $1)"
  SCREENER_DATA=$ROOT/runs/hf_verify/data SCREENER_RUNS=$ROOT/runs/hf_verify CUDA_VISIBLE_DEVICES=$1 \
    ~/.venvs/vllm/bin/python scripts/score_vllm.py $run --splits test test_other > runs/hf_verify/score_$2.log 2>&1 \
    && log "score $run done" || log "score $run FAILED"
}
( score 0 0.8B; score 0 9B ) & ( score 1 4B ) & wait
log "compare";  .venv/bin/python scripts/hf_verify.py compare >> $LOG 2>&1 && log "all done (runs/hf_verify/report.md)"
