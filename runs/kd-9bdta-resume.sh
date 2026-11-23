#!/bin/bash
# Resume of runs/kd-9bdta-queue.sh at step 4 (written 2026-11-23 for the move to a new server).
# Steps 1-3 are done and their outputs are in the LRZ bundle (README "Where data and models are stored"):
#   teacher OneJev-9B-step423__clefdta2018train__lr1e-4-ep1__seed1 (adapter on HF), teacher scores at step 120,
#   soft targets in data/processed/onejev/${B}__kd-9bdta-w0.5/.
# This script trains the students with the same arguments as steps 4/5 of the queue.
#
#   GPU=1 bash runs/kd-9bdta-resume.sh            # both students, 0.8B then 4B
#   GPU=0 bash runs/kd-9bdta-resume.sh 4B         # only the 4B student
# Log: runs/kd-9bdta-queue.log (same log as the queue)
set -u
cd "$(dirname "$0")/.."
GPU=${GPU:-1}
export CUDA_DEVICE_ORDER=PCI_BUS_ID CUDA_VISIBLE_DEVICES=$GPU PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True
LOG=runs/kd-9bdta-queue.log
log() { echo "$(date '+%F %T') $*" >> $LOG; }
B=review-criteria__record-title+abstract__label-abstract_else_final__train-neg1__plus-cochrane-train_neg1__slot
H=${HF_HUB_CACHE:-$HOME/.cache/huggingface/hub}
KD=kd-9bdta-w0.5
SIZES=${*:-0.8B 4B}

[ -f data/processed/onejev/${B}__$KD/train.jsonl ] || { echo "missing KD data; unpack the LRZ bundle first"; exit 1; }
# val.jsonl in the KD folder is an absolute symlink; point it at this checkout
for f in val.jsonl val.meta.jsonl; do ln -sfn "$PWD/data/processed/onejev/$B/$f" data/processed/onejev/${B}__$KD/$f; done

for SZ in $SIZES; do
  case $SZ in
    0.8B) REV=c02e305b430b56c1e82f9675ba8c293a22646891; GC=--no-gradient-checkpointing ;;
    4B)   REV=c5ab4dae8d9e3c12cf060db2c6487c08851fed06; GC= ;;
    *) echo "unknown size $SZ"; exit 1 ;;
  esac
  M=$H/models--OmniJev--OneJev-$SZ/snapshots/$REV
  [ -d "$M" ] || { echo "missing base model; run: hf download OmniJev/OneJev-$SZ --revision $REV"; exit 1; }
  RUNN=OneJev-${SZ}__plus-cochrane-train_neg1__slot-causal__${KD}__lora16__seed1
  # an unfinished copy from the old server (no adapter) is moved aside, never overwritten
  if [ -d runs/$RUNN ]; then mkdir -p runs/_aborted; mv runs/$RUNN runs/_aborted/$RUNN.$(date +%Y%m%d-%H%M); fi
  log "resume: student $SZ start (GPU $GPU)"
  .venv/bin/python scripts/train_onejev.py --data ${B}__$KD --val-every 423 -- \
    --model $M --train data/processed/onejev/${B}__$KD/train.jsonl \
    --name $RUNN --runs-dir runs --device cuda:0 --lr 2e-4 --epochs 1 --max-len 8192 --batch-tokens 16384 \
    --max-rows 64 --accum-rows 64 --lora-r 16 --lora-alpha 16 --lora-dropout 0 --weight-decay 0.01 --warmup-frac 0.0285 \
    --seed 1 --log-every 20 --lora-autocast $GC --save-every 423 > runs/kd-9bdta.student-$SZ.out 2>&1 \
    && log "resume: student $SZ done" || { log "resume: student $SZ FAILED"; exit 1; }
done
log "resume done"
