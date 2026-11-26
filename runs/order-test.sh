#!/bin/bash
# Review/record order in the state, scored with the trained 0.8B (Cochrane, 1 epoch, seed 1, step 2344) on GPU 0.
cd /home/josh/experiments/decision-model-screener
for o in default review-first; do
  .venv/bin/python scripts/score_val_order.py --run Qwen3.5-0.8B__review-criteria__record-title+abstract__label-abstract_else_final__train-neg1__plus-cochrane-train_neg1__steps2344__warmup60__seed1 --step 2344 --order $o --gpu 0 > runs/order-test.$o.out 2>&1
  echo "$(date '+%F %T') $o: exit $?" >> runs/order-test.log
done
