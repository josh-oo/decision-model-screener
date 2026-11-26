#!/bin/bash
# Queue (requested 2026-11-23), GPU 1, seed 1 only, each step only if the previous one succeeded:
#  1. 9B stage 2 on CLEF 2018 DTA training topics (FINDINGS entry 25): OneJev-9B step 423 (merged) + new LoRA r16,
#     lr 1e-4, 1 epoch of the 8,420 DTA rows, warmup 10%, cosine to 0, gradient checkpointing; val (17) scored at the end.
#  2. Teacher scores: that model scores all 149,998 train rows of the entry-21 data set (scripts/score_onejev_train.py).
#     The teacher saw no val/test labels (step 423 + DTA topics only), so the students stay zero-shot on val.
#  3. Soft targets 0.5 x label + 0.5 x teacher (recipe of entry 15; scripts/soft_targets_onejev.py).
#  4. Student OneJev-0.8B, entry-21 recipe (runs/onejev-slot.sh) on the soft targets.
#  5. Student OneJev-4B, same recipe; gradient checkpointing on.
# Log: runs/kd-9bdta-queue.log
set -u
cd /home/josh/experiments/decision-model-screener
export CUDA_DEVICE_ORDER=PCI_BUS_ID CUDA_VISIBLE_DEVICES=1 PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True
LOG=runs/kd-9bdta-queue.log
log() { echo "$(date '+%F %T') $*" >> $LOG; }
step() { log "$1: start"; shift_name=$1; shift; "$@" && log "$shift_name: done" || { log "$shift_name: FAILED"; exit 1; }; }
B=review-criteria__record-title+abstract__label-abstract_else_final__train-neg1__plus-cochrane-train_neg1__slot
H=$HOME/.cache/huggingface/hub
M9=runs/OneJev-9B__plus-cochrane-train_neg1__slot-causal__lora16__seed1/merged/adapter-step423
T=OneJev-9B-step423__clefdta2018train__lr1e-4-ep1__seed1
KD=kd-9bdta-w0.5

# wait for the 9B cross-fit on GPU 1 to finish
# until then scripts/hold_gpu.py holds the free memory of GPU 1 (requested 2026-11-23); released right before step 1
# (the cross-fit ended 01:25:27; the pgrep wait loop that was here also matched the launching shell, so it never ended)
while ! grep -q "all done" runs/clef-crossfit-9b.log; do sleep 5; done
[ -f runs/hold-gpu1.pid ] && kill $(cat runs/hold-gpu1.pid) 2>/dev/null && rm runs/hold-gpu1.pid && sleep 3
log "9B cross-fit finished; GPU 1 holder released; queue starts"

step "1 9B DTA adaptation" bash -c ".venv/bin/python scripts/train_onejev.py --data ${B}__clefdta2018train --val-every 100000 --no-eval-at-start -- \
  --model $M9 --train data/processed/onejev/${B}__clefdta2018train/train.jsonl \
  --name $T --runs-dir runs --device cuda:0 --lr 1e-4 --epochs 1 --max-len 8192 --batch-tokens 16384 \
  --max-rows 64 --accum-rows 64 --lora-r 16 --lora-alpha 16 --lora-dropout 0 --weight-decay 0.01 --warmup-frac 0.1 \
  --seed 1 --log-every 5 --lora-autocast --save-every 100000 > runs/kd-9bdta.1-teacher-adapt.out 2>&1"
STEP=$(.venv/bin/python -c "import json; print(json.loads(open('runs/$T/val_metrics.jsonl').readlines()[-1])['step'])")

step "2 teacher scores (step $STEP)" bash -c ".venv/bin/python scripts/score_onejev_train.py --run $T --data $B --model $M9 \
  --adapter runs/$T/adapter --step $STEP --gpu 1 > runs/kd-9bdta.2-teacher-scores.out 2>&1"

step "3 soft targets" bash -c ".venv/bin/python scripts/soft_targets_onejev.py --data $B \
  --scores runs/$T/train_scores/step-$(printf %06d $STEP).jsonl --name $KD --weight 0.5 > runs/kd-9bdta.3-soft.out 2>&1"

for S in "0.8B c02e305b430b56c1e82f9675ba8c293a22646891 --no-gradient-checkpointing" "4B c5ab4dae8d9e3c12cf060db2c6487c08851fed06 "; do
  set -- $S; SZ=$1; REV=$2; GC=${3:-}
  M=$H/models--OmniJev--OneJev-$SZ/snapshots/$REV
  RUNN=OneJev-${SZ}__plus-cochrane-train_neg1__slot-causal__${KD}__lora16__seed1
  step "4/5 student $SZ" bash -c ".venv/bin/python scripts/train_onejev.py --data ${B}__$KD --val-every 423 -- \
    --model $M --train data/processed/onejev/${B}__$KD/train.jsonl \
    --name $RUNN --runs-dir runs --device cuda:0 --lr 2e-4 --epochs 1 --max-len 8192 --batch-tokens 16384 \
    --max-rows 64 --accum-rows 64 --lora-r 16 --lora-alpha 16 --lora-dropout 0 --weight-decay 0.01 --warmup-frac 0.0285 \
    --seed 1 --log-every 20 --lora-autocast $GC --save-every 423 > runs/kd-9bdta.student-$SZ.out 2>&1"
done
log "queue done"
