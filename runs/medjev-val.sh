#!/bin/bash
# MedJev zero-shot on screening val (user, 2026-12-01; restarted 2026-12-04 after the 12-01 "No MedJev" decision
# was reopened by the user). Val only; test once per frozen configuration after looking at val.
# 0.8B (MedJev adapter, HF) on GPU 1; 4B pair (MedJev merged + same base without adapter, vLLM) on GPU 0.
set -uo pipefail
cd "$(dirname "$0")/.."
mkdir -p runs/medjev
LOG=runs/medjev/val.log; log() { echo "$(date -u '+%F %T') UTC $1" >> $LOG; }
export CUDA_DEVICE_ORDER=PCI_BUS_ID HF_HUB_OFFLINE=1
(
  export CUDA_VISIBLE_DEVICES=1
  log "start medjev_0.8B val"
  .venv/bin/python scripts/score_medjev_val.py --batch 4 > runs/medjev/val-0.8B.log 2>&1 && log "medjev_0.8B done" || log "medjev_0.8B FAILED"
) &
(
  export CUDA_VISIBLE_DEVICES=0
  for x in "data/models/Qwen3.5-4B-text qwen3.5_4B_text" "data/models/medjev-4b-merged medjev_4B"; do
    set -- $x; log "start $2 val"
    ~/.venvs/vllm/bin/python scripts/score_medjev4b_val.py $1 $2 > runs/medjev/val-$2.log 2>&1 && log "$2 done" || log "$2 FAILED"
  done
) &
wait
log "all done"
