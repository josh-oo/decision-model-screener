#!/bin/bash
# Resume of runs/kd-9bdta-queue.sh steps 4/5 (same commands). Step 4 died 2026-11-23 17:31 with CUDA OOM: another user's
# job took 30 GB of GPU 1 while the student loaded. Waits until GPU 1 has >= NEED GB free before each student, then
# starts it. Failed attempt kept as runs/OneJev-0.8B__...__seed1__oom-failed-20261123.
set -u
cd /home/josh/experiments/decision-model-screener
export CUDA_DEVICE_ORDER=PCI_BUS_ID CUDA_VISIBLE_DEVICES=1 PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True
LOG=runs/kd-9bdta-queue.log
log() { echo "$(date '+%F %T') $*" >> $LOG; }
step() { log "$1: start"; shift_name=$1; shift; "$@" && log "$shift_name: done" || { log "$shift_name: FAILED"; exit 1; }; }
free_gb() { nvidia-smi -i 1 --query-gpu=memory.free --format=csv,noheader,nounits | awk '{print int($1/1024)}'; }
B=review-criteria__record-title+abstract__label-abstract_else_final__train-neg1__plus-cochrane-train_neg1__slot
H=$HOME/.cache/huggingface/hub
KD=kd-9bdta-w0.5
for S in "0.8B c02e305b430b56c1e82f9675ba8c293a22646891 45 --no-gradient-checkpointing" "4B c5ab4dae8d9e3c12cf060db2c6487c08851fed06 45 "; do
  set -- $S; SZ=$1; REV=$2; NEED=$3; GC=${4:-}
  log "4/5 student $SZ: waiting for >= $NEED GB free on GPU 1"
  until [ $(free_gb) -ge $NEED ]; do sleep 20; done
  M=$H/models--OmniJev--OneJev-$SZ/snapshots/$REV
  RUNN=OneJev-${SZ}__plus-cochrane-train_neg1__slot-causal__${KD}__lora16__seed1
  step "4/5 student $SZ" bash -c ".venv/bin/python scripts/train_onejev.py --data ${B}__$KD --val-every 423 -- \
    --model $M --train data/processed/onejev/${B}__$KD/train.jsonl \
    --name $RUNN --runs-dir runs --device cuda:0 --lr 2e-4 --epochs 1 --max-len 8192 --batch-tokens 16384 \
    --max-rows 64 --accum-rows 64 --lora-r 16 --lora-alpha 16 --lora-dropout 0 --weight-decay 0.01 --warmup-frac 0.0285 \
    --seed 1 --log-every 20 --lora-autocast $GC --save-every 423 > runs/kd-9bdta.student-$SZ.out 2>&1"
done
log "queue done"
