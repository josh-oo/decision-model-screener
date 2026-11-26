#!/bin/bash
# 0.8B, best setup of FINDINGS entry 18 (SYNERGY+ and Cochrane, 2,344 steps, lr decaying to 0, warmup 60, batch 16 x 4,
# seed 1) with the review first in the state; the state order is the only change. GPU 0. Log: runs/review-first.log
cd /home/josh/experiments/decision-model-screener
LOG=runs/review-first.log
REQ=review-criteria__record-title+abstract__label-abstract_else_final__train-neg1__plus-cochrane-train_neg1
echo "$(date '+%F %T') seed=1: start" >> $LOG
.venv/bin/python scripts/train_decision_model.py --requests $REQ --model unsloth/Qwen3.5-0.8B \
  --max-steps 2344 --schedule-steps 2344 --warmup-steps 60 --batch 16 \
  --eval-steps 200,422,844,1266,1758,2344 --seed 1 --save-checkpoints --state-order review-first --gpu 0 \
  > runs/review-first.seed1.out 2>&1 && echo "$(date '+%F %T') seed=1: done" >> $LOG || echo "$(date '+%F %T') FAILED seed=1" >> $LOG
