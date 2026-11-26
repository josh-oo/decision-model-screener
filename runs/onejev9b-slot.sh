#!/bin/bash
# OneJev-9B version of FINDINGS entry 21 (open question 20: 9B ceiling run, in the slot format). Causal slot-readout
# model, OneJev training code unchanged, one article per row.
# Init OmniJev/OneJev-9B (da3299f), slot layout (review = state, article = question; scripts/slot_format.py),
# data and schedule as entry 18/20c (SYNERGY+ and Cochrane, 1 epoch, warmup 60 steps, cosine to 0, seed 1),
# LoRA r16/alpha16/dropout 0 on all linear projections, lr 2e-4, OneJev loss (CE + Brier) and augmentation.
# Steps hold >= 64 rows (2,114 steps). Adapters every 423 steps + final.
# Val is scored inside the training process (scripts/train_onejev.py): step 0 (base), every 423 steps, and the end.
# Only the model changes: OneJev-9B (da3299f, Apache-2.0) instead of OneJev-0.8B; gradient checkpointing on (off does not
# fit in 96 GB). Speed checks: runs/onejev9b-smoke.sh, runs/onejev9b-speed.sh (larger micro-batches: no gain).
# Holds a 50 GB placeholder (--reserve-gb) so GPU 0 stays at about 80 GB for the whole run. About 22 h per seed.
# GPU 0. Log: runs/onejev9b-slot.log
set -u
cd /home/josh/experiments/decision-model-screener
M=$HOME/.cache/huggingface/hub/models--OmniJev--OneJev-9B/snapshots/da3299f5c93868150ef4aecaf278098f0c3bd448
DN=review-criteria__record-title+abstract__label-abstract_else_final__train-neg1__plus-cochrane-train_neg1__slot
RUNN=OneJev-9B__plus-cochrane-train_neg1__slot-causal__lora16__seed1
LOG=runs/onejev9b-slot.log
export CUDA_DEVICE_ORDER=PCI_BUS_ID CUDA_VISIBLE_DEVICES=0 PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True

echo "$(date '+%F %T') train+val: start" >> $LOG
.venv/bin/python scripts/train_onejev.py --data $DN --val-every 423 --reserve-gb 50 -- \
  --model $M --train data/processed/onejev/$DN/train.jsonl \
  --name $RUNN --runs-dir runs --device cuda:0 --lr 2e-4 --epochs 1 --max-len 8192 --batch-tokens 16384 \
  --max-rows 64 --accum-rows 64 --lora-r 16 --lora-alpha 16 --lora-dropout 0 --weight-decay 0.01 --warmup-frac 0.0285 \
  --seed 1 --log-every 20 --lora-autocast --save-every 423 > runs/onejev9b-slot.train.out 2>&1 \
  && echo "$(date '+%F %T') train+val: done" >> $LOG || { echo "$(date '+%F %T') train+val: FAILED" >> $LOG; exit 1; }

.venv/bin/python scripts/onejev_run_files.py --run $RUNN --data $DN --model $M >> runs/onejev9b-slot.train.out 2>&1 \
  && echo "$(date '+%F %T') run files written (Unsloth layout)" >> $LOG
echo "$(date '+%F %T') all done" >> $LOG
