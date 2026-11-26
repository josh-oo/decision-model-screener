#!/bin/bash
# Stage 2: adapt the Cochrane-trained 0.8B slot model (entry 21, final adapter merged) on CLEF TAR val reviews,
# cross-fitted over 3 folds by review (scripts/clef_crossfit.py): fold k trains on the abstract-level labels of the
# other folds (all includes + 3 sampled negatives per include, ~1,110 rows) and scores only its own reviews, at step 0
# (= stage-1 model) and after training. New LoRA r16 on the merged model, lr 1e-4, 2 epochs (~35 steps), warmup 10%,
# cosine to 0, seed 1. GPU 1 (GPU 0 holds someone's vLLM server). Log: runs/clef-crossfit.log
# Usage: [TL=__tl0.5] [SEED=1] runs/clef-crossfit.sh [folds...]   (default 0 1 2)
# TL=__tl0.5: three-level targets (borderline = abstract include + final exclude -> 0.5), same rows otherwise.
set -u
cd /home/josh/experiments/decision-model-screener
M=runs/OneJev-0.8B__plus-cochrane-train_neg1__slot-causal__lora16__seed1/merged/adapter
B=review-criteria__record-title+abstract__label-abstract_else_final__train-neg1__plus-cochrane-train_neg1__slot
TL=${TL:-}; SEED=${SEED:-1}
LOG=runs/clef-crossfit.log
export CUDA_DEVICE_ORDER=PCI_BUS_ID CUDA_VISIBLE_DEVICES=1 PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True
for K in ${@:-0 1 2}; do
  DN=${B}__clef-cf3-f$K$TL
  RUNN=OneJev-0.8B-cochrane-slot__clef-cf3-f${K}${TL}__lr1e-4-ep2__seed$SEED
  echo "$(date '+%F %T') fold $K$TL seed $SEED: start" >> $LOG
  .venv/bin/python scripts/train_onejev.py --data $DN --val-every 100000 -- \
    --model $M --train data/processed/onejev/$DN/train.jsonl \
    --name $RUNN --runs-dir runs --device cuda:0 --lr 1e-4 --epochs 2 --max-len 8192 --batch-tokens 16384 \
    --max-rows 64 --accum-rows 64 --lora-r 16 --lora-alpha 16 --lora-dropout 0 --weight-decay 0.01 --warmup-frac 0.1 \
    --seed $SEED --log-every 5 --lora-autocast --no-gradient-checkpointing --save-every 100000 > runs/clef-crossfit.f$K$TL.seed$SEED.out 2>&1 \
    && echo "$(date '+%F %T') fold $K$TL seed $SEED: done" >> $LOG || { echo "$(date '+%F %T') fold $K$TL seed $SEED: FAILED" >> $LOG; exit 1; }
done
echo "$(date '+%F %T') all done" >> $LOG
