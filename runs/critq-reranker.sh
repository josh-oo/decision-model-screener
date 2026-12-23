#!/bin/bash
# Table tab:qa for Qwen3-Reranker (user, 2026-12-03): Akinseloyin questions on test + test_other, zero-shot and
# fine-tuned rerankers of Table tab:reranker (frozen; test scored once per model). GPU 0 only (GPU 1 busy).
# User 2026-12-03: 0.6B (ft seed 1 + zero-shot) as the test, then only 4B (zero-shot + ft), the comparable size
# (Reranker-4B vs OneJev-4B); no 0.6B seeds 2-3, no 8B. Restarted after the change; answers already cached are skipped.
# Pilot: CD012164 with 0.6B ft seed1 (runs/critq/logs/pilot_reranker.log; its answers are reused from the cache).
#   setsid nohup bash runs/critq-reranker.sh > runs/critq/logs/reranker.nohup 2>&1 &     log: runs/critq/logs/eval_rr_*.log
cd "$(dirname "$0")/.."
export CUDA_DEVICE_ORDER=PCI_BUS_ID CUDA_VISIBLE_DEVICES=0 HF_HUB_OFFLINE=1
FT=runs/reranker_ft; M=data/models
for pair in \
  "$FT/qwen3-reranker-0.6b-ft_seed1/stage2cont/merged reranker-0.6b-ft-cont_seed1" \
  "$M/Qwen3-Reranker-0.6B reranker-0.6b" \
  "$M/Qwen3-Reranker-4B reranker-4b" \
  "$FT/qwen3-reranker-4b-ft_seed1/stage2cont/merged reranker-4b-ft-cont_seed1"; do
  set -- $pair
  for split in test test_other; do
    grep -q "all done" runs/critq/logs/eval_rr_${2}_$split.log 2>/dev/null && continue   # keep the log of a finished split (rec/s)
    while [ "$(nvidia-smi -i 0 --query-compute-apps=pid --format=csv,noheader | wc -l)" -gt 0 ]; do sleep 120; done
    echo "$(date -u '+%F %T') UTC start $2 $split"
    ~/.venvs/vllm/bin/python scripts/critq_score_reranker.py results/critq/questions_akinseloyin_$split.json $1 $2 \
      --split $split > runs/critq/logs/eval_rr_${2}_$split.log 2>&1 || echo "FAILED $2 $split"
  done
done
echo "$(date -u '+%F %T') UTC all done"
