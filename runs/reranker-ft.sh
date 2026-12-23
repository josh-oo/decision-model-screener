#!/bin/bash
# Qwen3-Reranker-0.6B fine-tuned with our recipe (user, 2026-11-29; paper/NOTES.md "Why a decision model", control 2):
# 3 seeds, Cochrane -> DTA, last step; then val scoring in vLLM (as the zero-shot baseline). Test is NOT scored here:
# after the val sanity check, score test + test_other once per seed with scripts/score_baseline_vllm.py.
#   GPU 0: seed 1; GPU 1: seed 2 -> seed 3. About 4.2 h per seed.
#   setsid nohup bash runs/reranker-ft.sh > runs/reranker_ft/logs/nohup 2>&1 &      log: runs/reranker_ft/logs/run.log
set -uo pipefail
cd "$(dirname "$0")/.."
mkdir -p runs/reranker_ft
LOG=runs/reranker_ft/logs/run.log
log() { echo "$(date '+%F %T') $1" >> $LOG; }
export CUDA_DEVICE_ORDER=PCI_BUS_ID

one() { local gpu=$1 seed=$2 name=qwen3-reranker-0.6b-ft_seed$2
  log "GPU $gpu train seed $seed"
  CUDA_VISIBLE_DEVICES=$gpu .venv/bin/python scripts/train_reranker.py --seed $seed > runs/reranker_ft/logs/train_seed$seed.log 2>&1 \
    || { log "seed $seed train FAILED"; return 1; }
  log "GPU $gpu val scoring seed $seed"
  CUDA_VISIBLE_DEVICES=$gpu ~/.venvs/vllm/bin/python scripts/score_baseline_vllm.py reranker \
    runs/reranker_ft/$name/stage2/merged $name --splits val > runs/reranker_ft/logs/score_seed$seed.log 2>&1 \
    && log "seed $seed val done" || log "seed $seed val scoring FAILED"
}
one 0 1 & P0=$!
(one 1 2; one 1 3) & P1=$!
wait $P0 $P1
log "all done"
