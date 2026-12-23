#!/bin/bash
# Ablation "Cochrane stage only, no CLEF TAR stage" (user, 2026-12-01): the stage-1 adapters that the continued
# 0.8B models start from (runs/final/0.8B_cochrane_lr0.0001_seed{1,2,3}, last step 2,395 etc.), merged, scored in vLLM
# on the 17 val reviews, as the two-stage rows of tab:clef-only. No training. Test is not scored (appendix: val only).
#   setsid nohup bash runs/cochrane-only-val.sh > runs/final/logs/cochrane-only-val.nohup 2>&1 &   log: runs/final/logs/cochrane-only-val.log
set -uo pipefail
cd "$(dirname "$0")/.."
ROOT=$PWD; LOG=runs/final/logs/cochrane-only-val.log GPU=${GPU:-1}
log() { echo "$(date -u '+%F %T') UTC $1" >> $LOG; }
export SCREENER_DATA=$ROOT/data/release SCREENER_RUNS=$ROOT/runs/final ONEJEV=$ROOT/external/OneJev HF_HUB_OFFLINE=1
export CUDA_DEVICE_ORDER=PCI_BUS_ID
until [ -z "$(nvidia-smi -i $GPU --query-compute-apps=pid --format=csv,noheader)" ]; do sleep 60; done
for s in 1 2 3; do run=0.8B_cochrane_lr0.0001_seed$s
  log "GPU $GPU vLLM val $run"
  CUDA_VISIBLE_DEVICES=$GPU ~/.venvs/vllm/bin/python scripts/score_vllm.py $run --splits val > runs/final/logs/cochrane-only-val.$run.log 2>&1 \
    && log "$run done" || log "$run FAILED"
done
log "all done"
