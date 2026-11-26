#!/bin/bash
# Stage 2 (FINDINGS entry 23) for the 9B of entry 22: adapt OneJev-9B (checkpoint step 423, the best of entry 22, merged) on CLEF TAR val reviews,
# cross-fitted over the same 3 folds, binary abstract-level targets, same rows as the 0.8B runs (all includes + 3
# sampled negatives per include, ~1,110 rows). New LoRA r16, lr 1e-4, 2 epochs (~32 steps), warmup 10%, cosine to 0,
# seed 1, gradient checkpointing on (as entry 22). Only the held-out reviews are scored, after training; the "before"
# scores are entry 22's step 423. GPU 1. Log: runs/clef-crossfit-9b.log
set -u
cd /home/josh/experiments/decision-model-screener
M=runs/OneJev-9B__plus-cochrane-train_neg1__slot-causal__lora16__seed1/merged/adapter-step423
B=review-criteria__record-title+abstract__label-abstract_else_final__train-neg1__plus-cochrane-train_neg1__slot
LOG=runs/clef-crossfit-9b.log
export CUDA_DEVICE_ORDER=PCI_BUS_ID CUDA_VISIBLE_DEVICES=1 PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True
for K in ${@:-0 1 2}; do
  DN=${B}__clef-cf3-f$K
  RUNN=OneJev-9B-step423-cochrane-slot__clef-cf3-f${K}__lr1e-4-ep2__seed1
  echo "$(date '+%F %T') fold $K: start" >> $LOG
  .venv/bin/python scripts/train_onejev.py --data $DN --val-every 100000 --no-eval-at-start -- \
    --model $M --train data/processed/onejev/$DN/train.jsonl \
    --name $RUNN --runs-dir runs --device cuda:0 --lr 1e-4 --epochs 2 --max-len 8192 --batch-tokens 16384 \
    --max-rows 64 --accum-rows 64 --lora-r 16 --lora-alpha 16 --lora-dropout 0 --weight-decay 0.01 --warmup-frac 0.1 \
    --seed 1 --log-every 2 --lora-autocast --save-every 100000 > runs/clef-crossfit-9b.f$K.out 2>&1 \
    && echo "$(date '+%F %T') fold $K: done" >> $LOG || { echo "$(date '+%F %T') fold $K: FAILED" >> $LOG; exit 1; }
done
echo "$(date '+%F %T') all done" >> $LOG
