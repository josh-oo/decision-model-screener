#!/bin/bash
# OneJev-9B -> OneJev-4B and OneJev-0.8B distillation (open question 17 with the slot models). GPU 1. Queued:
#  1. teacher: the OneJev-9B slot run (final adapter, step 2114 = 1 epoch, the checkpoint to report; no step chosen on
#     val) scores all 149,998 train rows (its own training rows, as in entry 15). About 4 h.
#  2. derived data set: target yes = 0.5 * label + 0.5 * 9B p (entry 15 recipe); val unchanged.
#  3. student OneJev-0.8B (c02e305): exactly runs/onejev-slot.sh (entry 21, seed 1) except the target. About 2.6 h.
#  4. student OneJev-4B (c5ab4da, Apache-2.0): same setup; gradient checkpointing on (fit on 96 GB untested without).
#     No labels-only OneJev-4B run exists yet, so this one has no direct baseline.
# Never touches other processes: if GPU 1 is busy, the queue waits up to 30 min and then fails.
# Log: runs/distill-onejev9b.log
set -u
cd /home/josh/experiments/decision-model-screener
LOG=runs/distill-onejev9b.log
log() { echo "$(date '+%F %T') $*" >> $LOG; }
PY=.venv/bin/python
HUB=$HOME/.cache/huggingface/hub
M9=$HUB/models--OmniJev--OneJev-9B/snapshots/da3299f5c93868150ef4aecaf278098f0c3bd448
M4=$HUB/models--OmniJev--OneJev-4B/snapshots/c5ab4dae8d9e3c12cf060db2c6487c08851fed06
M08=$HUB/models--OmniJev--OneJev-0.8B/snapshots/c02e305b430b56c1e82f9675ba8c293a22646891
DN=review-criteria__record-title+abstract__label-abstract_else_final__train-neg1__plus-cochrane-train_neg1__slot
TEACHER=OneJev-9B__plus-cochrane-train_neg1__slot-causal__lora16__seed1
SCORES=runs/$TEACHER/train_scores/step-002114.jsonl
KD=kd-9b-w0.5
DNKD=${DN}__$KD
export CUDA_DEVICE_ORDER=PCI_BUS_ID CUDA_VISIBLE_DEVICES=1 PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True

wait_gpu() {
  for i in $(seq 30); do
    nvidia-smi --id=1 --query-compute-apps=pid --format=csv,noheader | grep -q . || return 0
    sleep 60
  done
  log "FAILED: GPU 1 in use by $(nvidia-smi --id=1 --query-compute-apps=pid,used_memory --format=csv,noheader | tr '\n' ' ')"
  exit 1
}

[ -f $M4/config.json ] || { log "FAILED: OneJev-4B not downloaded ($M4)"; exit 1; }

wait_gpu
if [ ! -f $SCORES ]; then
  log "teacher: score train rows with $TEACHER step 2114"
  $PY scripts/score_onejev_train.py --run $TEACHER --data $DN --model $M9 --adapter runs/$TEACHER/adapter \
    --step 2114 --gpu 1 >> runs/distill-onejev9b.score.out 2>&1 || { log "FAILED scoring"; exit 1; }
fi
log "teacher scores: $(tail -1 runs/distill-onejev9b.score.out)"

if [ ! -d data/processed/onejev/$DNKD ]; then
  $PY scripts/soft_targets_onejev.py --data $DN --scores $SCORES --name $KD --weight 0.5 \
    >> runs/distill-onejev9b.score.out 2>&1 || { log "FAILED soft targets"; exit 1; }
fi
log "data: $DNKD"

student() {  # size model_path extra_args
  local RUNN=OneJev-$1__plus-cochrane-train_neg1__slot-causal__lora16__${KD}__seed1
  wait_gpu
  log "student $1: start ($RUNN)"
  $PY scripts/train_onejev.py --data $DNKD --val-every 423 -- \
    --model $2 --train data/processed/onejev/$DNKD/train.jsonl \
    --name $RUNN --runs-dir runs --device cuda:0 --lr 2e-4 --epochs 1 --max-len 8192 --batch-tokens 16384 \
    --max-rows 64 --accum-rows 64 --lora-r 16 --lora-alpha 16 --lora-dropout 0 --weight-decay 0.01 --warmup-frac 0.0285 \
    --seed 1 --log-every 20 --lora-autocast $3 --save-every 423 > runs/distill-onejev9b.student-$1.out 2>&1 \
    || { log "FAILED student $1"; return 1; }
  $PY scripts/onejev_run_files.py --run $RUNN --data $DNKD --model $2 >> runs/distill-onejev9b.student-$1.out 2>&1
  log "student $1: done"
}

student 0.8B $M08 --no-gradient-checkpointing || exit 1
student 4B $M4 "" || exit 1
log "all done"
