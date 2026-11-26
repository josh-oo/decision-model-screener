#!/bin/bash
# Speed/memory variants for the OneJev-9B slot run: micro-batch size (--batch-tokens) and gradient checkpointing.
# Effective batch unchanged (>= 64 rows per optimizer step). Each: OneJev --worst-case auto (30 worst micro-batches). GPU 0.
set -u
cd /home/josh/experiments/decision-model-screener
M=$HOME/.cache/huggingface/hub/models--OmniJev--OneJev-9B/snapshots/da3299f5c93868150ef4aecaf278098f0c3bd448
DN=review-criteria__record-title+abstract__label-abstract_else_final__train-neg1__plus-cochrane-train_neg1__slot
export CUDA_DEVICE_ORDER=PCI_BUS_ID CUDA_VISIBLE_DEVICES=0 PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True
while pgrep -f "onejev9b-smoke.sh" >/dev/null; do sleep 20; done
for v in "16384 gc" "16384 nogc" "32768 gc" "32768 nogc" "65536 gc"; do
  set -- $v; bt=$1; gc=$2; flag=""; [ $gc = nogc ] && flag="--no-gradient-checkpointing"
  out=runs/onejev9b-speed.bt$bt-$gc.out
  echo "$(date '+%F %T') batch-tokens $bt $gc"
  (cd external/OneJev && PYTHONPATH=. ../../.venv/bin/python -m train.sft --model $M \
    --train ../../data/processed/onejev/$DN/train.jsonl --runs-dir ../../runs/_smoke --name onejev9b-speed-$bt-$gc \
    --device cuda:0 --lr 2e-4 --epochs 1 --max-len 8192 --batch-tokens $bt --max-rows 64 --accum-rows 64 \
    --lora-r 16 --lora-alpha 16 --lora-dropout 0 --weight-decay 0.01 --warmup-frac 0.0285 --seed 1 --log-every 1 \
    --lora-autocast $flag --worst-case auto) > $out 2>&1 && grep -E "^done:" $out || echo "FAILED: $(grep -m1 -E 'OutOfMemory|Error' $out)"
  grep -oE "mem [0-9.]+G" $out | sort -t' ' -k2 -n | tail -1; grep -E "steps per epoch" $out | head -1 | cut -c1-160
done
echo "$(date '+%F %T') all done"
