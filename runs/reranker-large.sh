#!/bin/bash
# Rearranged 2026-11-30 ~00:15 CET (user): each size starts as soon as its GPU's lane of runs/retrain-test2.sh is done
# (8B: "lane0 done"; 4B: "lane1 done" and the zero-shot Reranker-4B scoring "all done").
# Fine-tuned Qwen3-Reranker-4B and -8B with our recipe (continued adapter; user, 2026-11-29), seed 1 each, as our 4B
# and 9B: stage 1 Cochrane (~17 h / ~25 h), stage 2 DTA continued, last step; vLLM val, then test + test_other once
# (val gate: MAP abs >= 45). Starts only after tonight's zero-shot baselines (runs/baselines/logs/qwen.log "all done") and
# runs/retrain-test.sh ("all done"), so neither queue is blocked for a day. A 20-step pilot per size first.
#   GPU 0: 8B; GPU 1: 4B.
#   setsid nohup bash runs/reranker-large.sh > runs/reranker_ft/logs/large.nohup 2>&1 &     log: runs/reranker_ft/logs/large.log
set -uo pipefail
cd "$(dirname "$0")/.."
LOG=runs/reranker_ft/logs/large.log
log() { echo "$(date '+%F %T') $1" >> $LOG; }
export CUDA_DEVICE_ORDER=PCI_BUS_ID PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True
VLLM=~/.venvs/vllm/bin/python
free_gpu() {
  while true; do
    until [ -z "$(nvidia-smi -i $1 --query-compute-apps=pid --format=csv,noheader)" ]; do sleep 60; done
    sleep 30; [ -z "$(nvidia-smi -i $1 --query-compute-apps=pid --format=csv,noheader)" ] && return
  done
}
val_ok() {
  .venv/bin/python -c "
import sys, pandas as pd; sys.path.insert(0, 'release')
from screener.metrics import per_review
d = per_review(pd.read_json('$1', lines=True)); m = d[(d.level == 'abstract') & (d.metric == 'MAP')].value.mean()
print(f'val MAP abs {m:.1f}'); sys.exit(0 if m >= 45 else 1)" >> $LOG 2>&1
}
one() { local gpu=$1 size=$2 lo=${2,,} run name
  run=runs/reranker_ft/qwen3-reranker-$lo-ft_seed1 name=qwen3-reranker-$lo-ft-cont_seed1
  free_gpu $gpu; log "GPU $gpu pilot $size"
  CUDA_VISIBLE_DEVICES=$gpu .venv/bin/python scripts/train_reranker.py --size $size --seed 1 --pilot > runs/reranker_ft/logs/pilot-$lo.log 2>&1 \
    && [ -f runs/reranker_ft/pilot-$lo/stage2cont/merged/config.json ] && rm -rf runs/reranker_ft/pilot-$lo && log "pilot $size ok" \
    || { log "pilot $size FAILED, see runs/reranker_ft/logs/pilot-$lo.log"; return 1; }
  log "GPU $gpu train $size"
  CUDA_VISIBLE_DEVICES=$gpu .venv/bin/python scripts/train_reranker.py --size $size --seed 1 > runs/reranker_ft/logs/train_${lo}_seed1.log 2>&1 \
    || { log "train $size FAILED"; return 1; }
  log "GPU $gpu val $size"
  CUDA_VISIBLE_DEVICES=$gpu $VLLM scripts/score_baseline_vllm.py reranker $run/stage2cont/merged $name --splits val \
    > runs/reranker_ft/logs/score_${lo}.val.log 2>&1 || { log "val $size FAILED"; return 1; }
  val_ok runs/baselines/$name/vllm/val_scores.jsonl || { log "$size val gate FAILED, test not scored"; return 1; }
  free_gpu $gpu; log "GPU $gpu test $size"
  CUDA_VISIBLE_DEVICES=$gpu $VLLM scripts/score_baseline_vllm.py reranker $run/stage2cont/merged $name --splits test test_other \
    > runs/reranker_ft/logs/score_${lo}.test.log 2>&1 && log "$size test done" || log "test $size FAILED"
}
log "queued: waits for the zero-shot baselines and runs/retrain-test.sh"
(until grep -q "lane0 done" runs/final/logs/retrain-test.log; do sleep 120; done; one 0 8B) & P0=$!
(until grep -q "lane1 done" runs/final/logs/retrain-test.log && grep -q "all done" runs/baselines/logs/qwen.log; do sleep 120; done; one 1 4B) & P1=$!
wait $P0 $P1
log "all done"
