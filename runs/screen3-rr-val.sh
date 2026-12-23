#!/bin/bash
# Three-option task for the rerankers, val only (user 2026-12-04; design paper/NOTES.md 2026-12-04,
# scripts/screen3_score_reranker.py). Two queues, one per GPU; each waits while its GPU is busy.
# Pilot: CD010355, Reranker-0.6B zero-shot (runs/screen3/logs/pilot_rr.log, tag _pilot, not used).
#   setsid nohup bash runs/screen3-rr-val.sh 0 > runs/screen3/logs/rr_val_gpu0.nohup 2>&1 &
#   setsid nohup bash runs/screen3-rr-val.sh 1 > runs/screen3/logs/rr_val_gpu1.nohup 2>&1 &
cd "$(dirname "$0")/.."
export CUDA_DEVICE_ORDER=PCI_BUS_ID CUDA_VISIBLE_DEVICES=$1 HF_HUB_OFFLINE=1
FT=runs/reranker_ft; M=data/models
if [ "$1" = 0 ]; then
  LIST="$M/Qwen3-Reranker-8B:reranker-8b $FT/qwen3-reranker-8b-ft_seed1/stage2cont/merged:reranker-8b-ft-cont_seed1
        $FT/qwen3-reranker-0.6b-ft_seed3/stage2cont/merged:reranker-0.6b-ft-cont_seed3"
else
  LIST="$M/Qwen3-Reranker-0.6B:reranker-0.6b $FT/qwen3-reranker-0.6b-ft_seed1/stage2cont/merged:reranker-0.6b-ft-cont_seed1
        $FT/qwen3-reranker-0.6b-ft_seed2/stage2cont/merged:reranker-0.6b-ft-cont_seed2
        $M/Qwen3-Reranker-4B:reranker-4b $FT/qwen3-reranker-4b-ft_seed1/stage2cont/merged:reranker-4b-ft-cont_seed1"
fi
for pair in $LIST; do
  m=${pair%%:*}; n=${pair##*:}
  while [ "$(nvidia-smi -i $1 --query-compute-apps=pid --format=csv,noheader | wc -l)" -gt 0 ]; do sleep 60; done
  echo "$(date -u '+%F %T') UTC start $n"
  ~/.venvs/vllm/bin/python scripts/screen3_score_reranker.py $m $n > runs/screen3/logs/val_rr_$n.log 2>&1 || echo "FAILED $n"
done
echo "$(date -u '+%F %T') UTC all done"
