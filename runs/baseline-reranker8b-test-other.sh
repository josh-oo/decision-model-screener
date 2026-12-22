#!/bin/bash
# Zero-shot Qwen3-Reranker-8B on the 11 test_other reviews (user 2026-12-22: fill the empty Reranker-8B row of
# tab:reranker). val and test (20 reviews) were scored 2026-12-01 by runs/baseline-reranker8b.sh (pilot passed then);
# score_baseline_vllm.py skips splits whose score file exists, so only test_other runs. Same model, revision, settings.
#   GPU=1 setsid nohup bash runs/baseline-reranker8b-test-other.sh >> runs/baselines/logs/reranker8b.log 2>&1 &
set -uo pipefail
cd "$(dirname "$0")/.."
PY=~/.venvs/vllm/bin/python GPU=${GPU:-1} n=Qwen3-Reranker-8B name=qwen3-reranker-8b
export CUDA_DEVICE_ORDER=PCI_BUS_ID
log() { echo "$(date -u '+%F %T') UTC $1"; }
while [ "$(nvidia-smi -i $GPU --query-compute-apps=pid --format=csv,noheader | wc -l)" -gt 0 ]; do
  log "GPU $GPU busy, waiting"; sleep 300; done
log "GPU $GPU score $n test_other"
CUDA_VISIBLE_DEVICES=$GPU $PY scripts/score_baseline_vllm.py reranker data/models/$n $name \
  --splits test_other && log "test_other done" || log "scoring failed"
