#!/bin/bash
# Fixes for the falling abstract-level WSS@95% of the Cochrane runs (FINDINGS entries 19, 21; 9B run of 2026-11-22).
# Same as runs/onejev-slot.sh (entry 21: OneJev-0.8B, causal slot, 1 epoch, warmup, cosine to 0, LoRA r16, lr 2e-4,
# seed 1); only the training set differs, built by scripts/derive_onejev_set.py:
#   neg0.2   : Cochrane negatives (PubMed similar articles) get target yes=0.2 instead of 0
#   frac0.33 : Cochrane rows of a random 1/3 of the Cochrane reviews only (1 epoch is then ~1,040 steps)
# Usage: runs/onejev-cochrane-fix.sh <suffix> <gpu>
set -u
cd /home/josh/experiments/decision-model-screener
SUF=$1; GPU=$2
M=$HOME/.cache/huggingface/hub/models--OmniJev--OneJev-0.8B/snapshots/c02e305b430b56c1e82f9675ba8c293a22646891
DN=review-criteria__record-title+abstract__label-abstract_else_final__train-neg1__plus-cochrane-train_neg1__slot__cochrane-$SUF
RUNN=OneJev-0.8B__plus-cochrane-train_neg1__slot-causal__cochrane-${SUF}__lora16__seed1
LOG=runs/onejev-cochrane-$SUF.log
export CUDA_DEVICE_ORDER=PCI_BUS_ID CUDA_VISIBLE_DEVICES=$GPU PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True

echo "$(date '+%F %T') train+val: start (GPU $GPU)" >> $LOG
.venv/bin/python scripts/train_onejev.py --data $DN --val-every 423 -- \
  --model $M --train data/processed/onejev/$DN/train.jsonl \
  --name $RUNN --runs-dir runs --device cuda:0 --lr 2e-4 --epochs 1 --max-len 8192 --batch-tokens 16384 \
  --max-rows 64 --accum-rows 64 --lora-r 16 --lora-alpha 16 --lora-dropout 0 --weight-decay 0.01 --warmup-frac 0.0285 \
  --seed 1 --log-every 20 --lora-autocast --no-gradient-checkpointing --save-every 423 > runs/onejev-cochrane-$SUF.train.out 2>&1 \
  && echo "$(date '+%F %T') train+val: done" >> $LOG || { echo "$(date '+%F %T') train+val: FAILED" >> $LOG; exit 1; }
.venv/bin/python scripts/onejev_run_files.py --run $RUNN --data $DN --model $M >> runs/onejev-cochrane-$SUF.train.out 2>&1 \
  && echo "$(date '+%F %T') run files written (Unsloth layout)" >> $LOG
echo "$(date '+%F %T') all done" >> $LOG
