#!/bin/bash
# Zero-shot Qwen3-Reranker-8B (user, 2026-12-01), same procedure as Reranker-4B in runs/baselines-qwen.sh:
# pilot on 2,000 val records (must give varied scores), then val + test + test_other once. Weights downloaded
# 2026-11-29 (runs/download-model.sh, sha256 checked, pinned revision in data/models/_meta/Qwen3-Reranker-8B.json).
#   setsid nohup bash runs/baseline-reranker8b.sh >> runs/baselines/logs/reranker8b.log 2>&1 &
set -uo pipefail
cd "$(dirname "$0")/.."
PY=~/.venvs/vllm/bin/python GPU=${GPU:-0} n=Qwen3-Reranker-8B name=qwen3-reranker-8b
export CUDA_DEVICE_ORDER=PCI_BUS_ID
log() { echo "$(date -u '+%F %T') UTC $1"; }
while [ "$(nvidia-smi -i $GPU --query-compute-apps=pid --format=csv,noheader | wc -l)" -gt 0 ]; do
  log "GPU $GPU busy, waiting"; sleep 300; done
log "GPU $GPU pilot $n"
CUDA_VISIBLE_DEVICES=$GPU $PY scripts/score_baseline_vllm.py reranker data/models/$n $name \
  --splits val --limit 2000 --tag _pilot || { log "pilot failed"; exit 1; }
$PY - $name <<'PY' || { log "pilot check failed, not scoring"; exit 1; }
import json, sys
rec = json.loads(open(f"runs/baselines/{sys.argv[1]}/vllm_pilot/speed.jsonl").read().splitlines()[-1])
print(sys.argv[1], "pilot: distinct p", rec["distinct_p"], "rec/s", rec["records_per_s"])
assert rec["distinct_p"] > 200, "scores barely vary"
PY
log "GPU $GPU score $n"
CUDA_VISIBLE_DEVICES=$GPU $PY scripts/score_baseline_vllm.py reranker data/models/$n $name \
  --splits val test test_other && log "all done" || log "scoring failed"
