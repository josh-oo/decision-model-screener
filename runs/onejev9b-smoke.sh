#!/bin/bash
# Pre-launch checks for the OneJev-9B slot run (setup of runs/onejev-slot.sh, only the model size changes; gradient
# checkpointing on). 1) worst-case memory: one training step on each of OneJev's worst micro-batches of the epoch plan;
# 2) timing: 10 steps + val scoring of 500 rows through scripts/train_onejev.py, no Trackio. GPU 0. Not a result.
set -u
cd /home/josh/experiments/decision-model-screener
M=$HOME/.cache/huggingface/hub/models--OmniJev--OneJev-9B/snapshots/da3299f5c93868150ef4aecaf278098f0c3bd448
DN=review-criteria__record-title+abstract__label-abstract_else_final__train-neg1__plus-cochrane-train_neg1__slot
export CUDA_DEVICE_ORDER=PCI_BUS_ID CUDA_VISIBLE_DEVICES=0 PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True
COMMON="--model $M --train data/processed/onejev/$DN/train.jsonl --runs-dir runs --device cuda:0 --lr 2e-4 --epochs 1
  --max-len 8192 --batch-tokens 16384 --max-rows 64 --accum-rows 64 --lora-r 16 --lora-alpha 16 --lora-dropout 0
  --weight-decay 0.01 --warmup-frac 0.0285 --seed 1 --log-every 1 --lora-autocast"

echo "$(date '+%F %T') worst-case memory check"
(cd external/OneJev && PYTHONPATH=. ../../.venv/bin/python -m train.sft ${COMMON//--runs-dir runs/--runs-dir ../../runs/_smoke} \
  --train ../../data/processed/onejev/$DN/train.jsonl --name onejev9b-worstcase --worst-case auto) \
  > runs/onejev9b-smoke.worstcase.out 2>&1 || { echo "worst-case FAILED"; tail -20 runs/onejev9b-smoke.worstcase.out; exit 1; }
tail -15 runs/onejev9b-smoke.worstcase.out

echo "$(date '+%F %T') timing: 10 steps + 500 val rows"
.venv/bin/python scripts/train_onejev.py --data $DN --val-every 1000 --val-limit 500 --no-track -- $COMMON \
  --name _smoke-onejev9b --max-steps 10 --save-every 100000 > runs/onejev9b-smoke.timing.out 2>&1 \
  || { echo "timing FAILED"; tail -20 runs/onejev9b-smoke.timing.out; exit 1; }
tail -15 runs/onejev9b-smoke.timing.out
echo "$(date '+%F %T') done"
