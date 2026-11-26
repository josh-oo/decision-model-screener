#!/bin/bash
# 0.8B, all 92 train reviews, warmup 60 steps, 3 training seeds, checkpoints at each eval (FINDINGS entry 11 follow-up)
cd /home/josh/experiments/decision-model-screener
for seed in 1 2 3; do
  echo "$(date '+%F %T') seed=$seed: start"
  .venv/bin/python scripts/train_decision_model.py --requests review-criteria__record-title+abstract__label-abstract_else_final__train-neg1 --model unsloth/Qwen3.5-0.8B \
    --max-steps 844 --schedule-steps 4220 --warmup-steps 60 --batch 64 \
    --eval-steps 100,200,300,422,633,844 --seed $seed --save-checkpoints \
    > runs/seeds-warmup.seed$seed.out 2>&1 \
    && echo "$(date '+%F %T') seed=$seed: done" \
    || { echo "$(date '+%F %T') seed=$seed: FAILED, see runs/seeds-warmup.seed$seed.out"; exit 1; }
done
echo "all done"
