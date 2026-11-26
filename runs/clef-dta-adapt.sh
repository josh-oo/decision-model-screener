#!/bin/bash
# Stage 2 from CLEF TAR 2018 Task 2 training topics (36 Cochrane DTA reviews with criteria; scripts/build_clef_dta_adapt.py)
# instead of cross-fitting on the val reviews (FINDINGS entry 23). Start model: 0.8B slot model of entry 21 (merged).
# Same recipe as the cross-fit: new LoRA r16, lr 1e-4, warmup 10%, cosine to 0, binary abstract-level targets, all
# includes + 3 sampled negatives per include; but 1 epoch of 8,420 rows (~132 steps) instead of 2 epochs of ~1,110.
# Scores all 17 val reviews once at the end ("before" = entry 21 merged, 58.47 / 59.10 / 64.22 / 81.39).
# GPU 0 (user's permission, 2026-11-23), holding >= 70 GB the whole time: scripts/hold_gpu.py holds 70 GB until the
# run starts, the run reserves 45 GB on top of its own ~25-37 GB, and the holder takes over again at the end.
set -u
cd /home/josh/experiments/decision-model-screener
M=runs/OneJev-0.8B__plus-cochrane-train_neg1__slot-causal__lora16__seed1/merged/adapter
DN=review-criteria__record-title+abstract__label-abstract_else_final__train-neg1__plus-cochrane-train_neg1__slot__clefdta2018train
RUNN=OneJev-0.8B-cochrane-slot__clefdta2018train__lr1e-4-ep1__seed1
LOG=runs/clef-dta-adapt.log
export CUDA_DEVICE_ORDER=PCI_BUS_ID CUDA_VISIBLE_DEVICES=0 PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True
hold() { nohup .venv/bin/python scripts/hold_gpu.py --gb 70 > runs/hold-gpu0.out 2>&1 & echo $! > runs/hold-gpu0.pid; }
[ -f runs/hold-gpu0.pid ] && kill $(cat runs/hold-gpu0.pid) 2>/dev/null; sleep 2
echo "$(date '+%F %T') train+val: start (GPU 0)" >> $LOG
.venv/bin/python scripts/train_onejev.py --data $DN --val-every 100000 --no-eval-at-start --reserve-gb 45 -- \
  --model $M --train data/processed/onejev/$DN/train.jsonl \
  --name $RUNN --runs-dir runs --device cuda:0 --lr 1e-4 --epochs 1 --max-len 8192 --batch-tokens 16384 \
  --max-rows 64 --accum-rows 64 --lora-r 16 --lora-alpha 16 --lora-dropout 0 --weight-decay 0.01 --warmup-frac 0.1 \
  --seed 1 --log-every 10 --lora-autocast --no-gradient-checkpointing --save-every 100000 > runs/clef-dta-adapt.out 2>&1 \
  && echo "$(date '+%F %T') train+val: done" >> $LOG || echo "$(date '+%F %T') train+val: FAILED" >> $LOG
hold
echo "$(date '+%F %T') holder restarted (70 GB on GPU 0)" >> $LOG
