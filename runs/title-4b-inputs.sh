#!/bin/bash
# Inference-input check for the 4B title model (user, 2026-12-02), as for the 0.8B (vllm_notitle / vllm_titleonly):
# score the title-trained 4B (runs/title/4B_cochrane_lr0.0001_dta_cont_seed1) on val with
#   _notitle   = criteria only (data/release, the input of the untitled models)
#   _titleonly = review title only (data/release_titleonly)
# Same model, same records, same vLLM settings; only the review state changes. Val only (test untouched).
# Waits for runs/title-4b.sh to finish and for GPU 1 to be free.
#   setsid nohup bash runs/title-4b-inputs.sh > runs/title/logs/4b-inputs.nohup 2>&1 &   log: runs/title/logs/title-ablation.log
set -uo pipefail
cd "$(dirname "$0")/.."
ROOT=$PWD; GPU=${GPU:-1}; RUN=4B_cochrane_lr0.0001_dta_cont_seed1; LOG=runs/title/logs/title-ablation.log
log() { echo "$(date -u '+%F %T') UTC 4B $1 (GPU $GPU, runs/title-4b-inputs.sh)" >> $LOG; }
export SCREENER_RUNS=$ROOT/runs/title ONEJEV=$ROOT/external/OneJev HF_HUB_OFFLINE=1
export CUDA_DEVICE_ORDER=PCI_BUS_ID CUDA_VISIBLE_DEVICES=$GPU
while pgrep -f "bash runs/title-4b.sh" > /dev/null; do sleep 60; done
[ -f runs/title/$RUN/vllm/val_scores.jsonl ] || { log "normal vLLM val missing, inputs check not started"; exit 1; }
until [ -z "$(nvidia-smi -i $GPU --query-compute-apps=pid --format=csv,noheader)" ]; do sleep 60; done
for v in notitle:release titleonly:release_titleonly; do
  tag=${v%%:*}; data=${v#*:}
  log "vLLM val _$tag ($data)"
  SCREENER_DATA=$ROOT/data/$data ~/.venvs/vllm/bin/python scripts/score_vllm.py $RUN --splits val --tag _$tag \
    > runs/title/logs/4b_${tag}_seed1.log 2>&1 && log "_$tag done" || log "_$tag FAILED"
done
