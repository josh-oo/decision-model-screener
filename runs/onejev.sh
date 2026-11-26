#!/bin/bash
# OneJev slot-readout model (LM-head letter readout, causal), 0.8B, initialised from OmniJev/OneJev-0.8B (pinned),
# trained on the best Unsloth setup's data (SYNERGY+ and Cochrane, review first, 1 epoch, lr decaying to 0, seed 1).
# Compare with FINDINGS entry 20c (Unsloth Clef head, review first). Step 0 was scored separately (runs/onejev-step0.out).
# LoRA r16/alpha16/dropout 0 and lr 2e-4 as in the Unsloth runs; OneJev's loss (CE + Brier), option-order and state
# serialisation augmentation, AdamW betas (0.9, 0.95). Steps hold >= 64 rows (2,109 steps for the epoch).
# Adapters every 422 steps and at the end; each is scored on val afterwards. GPU 0 (GPU 1 is used by another user).
set -u
cd /home/josh/experiments/decision-model-screener
M=$HOME/.cache/huggingface/hub/models--OmniJev--OneJev-0.8B/snapshots/c02e305b430b56c1e82f9675ba8c293a22646891
DN=review-criteria__record-title+abstract__label-abstract_else_final__train-neg1__plus-cochrane-train_neg1__review-first
D=data/processed/onejev/$DN
RUNN=OneJev-0.8B__train-neg1__plus-cochrane-train_neg1__review-first__lora16__seed1
LOG=runs/onejev.log
export CUDA_DEVICE_ORDER=PCI_BUS_ID CUDA_VISIBLE_DEVICES=0 PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True

echo "$(date '+%F %T') train: start" >> $LOG
(cd external/OneJev && ../../.venv/bin/python -m train.sft --model $M --train ../../$D/train.jsonl --name $RUNN \
  --runs-dir ../../runs --device cuda:0 --lr 2e-4 --epochs 1 --max-len 8192 --batch-tokens 16384 --max-rows 64 \
  --accum-rows 64 --lora-r 16 --lora-alpha 16 --lora-dropout 0 --weight-decay 0.01 --warmup-frac 0.0285 --seed 1 \
  --log-every 20 --lora-autocast --no-gradient-checkpointing --save-every 422) > runs/onejev.train.out 2>&1 \
  && echo "$(date '+%F %T') train: done" >> $LOG || { echo "$(date '+%F %T') train: FAILED" >> $LOG; exit 1; }

for a in $(ls -d runs/$RUNN/adapter-step* | sort -V) runs/$RUNN/adapter; do
  step=$(basename $a | sed 's/adapter-step//; s/^adapter$/2109/')
  .venv/bin/python scripts/score_onejev.py --run $RUNN --data $DN --model $M --adapter $a --step $step --gpu 0 \
    >> runs/onejev.eval.out 2>&1 && echo "$(date '+%F %T') eval step $step: done" >> $LOG \
    || echo "$(date '+%F %T') eval step $step: FAILED" >> $LOG
done
