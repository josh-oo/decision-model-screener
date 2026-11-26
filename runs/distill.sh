#!/bin/bash
# 4B -> 0.8B distillation, queued after the labels-abstract runs. Log: runs/distill.log
#  1. the existing 4B run (trained on all 92 train reviews, checkpoint 844 = 2 epochs) scores every train request;
#     these are its own training records, so its scores are closer to the labels than on unseen records
#  2. three 0.8B students on all 92 reviews, target = 0.5 * label + 0.5 * teacher p, otherwise identical to the
#     warmup seeds (runs/seeds-warmup.sh), so the target is the only factor that changes
cd /home/josh/experiments/decision-model-screener
LOG=runs/distill.log
log() { echo "$(date '+%F %T') $*" >> $LOG; }
SRC=review-criteria__record-title+abstract__label-abstract_else_final__train-neg1
TEACHER=Qwen3.5-4B__${SRC}
SCORES=runs/$TEACHER/train_scores/${SRC}__step-844.jsonl
PY=.venv/bin/python

log "waiting for labels-abstract to finish"
until grep -qE "seed=3: done|FAILED" runs/labels-abstract.log; do sleep 60; done
for i in $(seq 30); do   # up to 30 min for GPU 1 to be released; never touch other processes
  nvidia-smi --id=1 --query-compute-apps=pid --format=csv,noheader | grep -q . || break
  sleep 60
done
if nvidia-smi --id=1 --query-compute-apps=pid --format=csv,noheader | grep -q .; then
  log "FAILED: GPU 1 still in use by $(nvidia-smi --id=1 --query-compute-apps=pid,used_memory --format=csv,noheader | tr '\n' ' ')"; exit 1
fi
log "GPU 1 free, starting"

if [ ! -f $SCORES ]; then
  log "teacher: score the train requests with $TEACHER step 844"
  $PY scripts/score_train.py --run $TEACHER --step 844 --requests $SRC --allow-seen \
    > runs/distill.score.out 2>&1 || { log "FAILED scoring"; exit 1; }
fi
log "teacher scores: $(tail -1 runs/distill.score.out)"

for seed in 1 2 3; do
  log "student seed=$seed: start"
  $PY scripts/train_decision_model.py --requests $SRC --model unsloth/Qwen3.5-0.8B \
    --max-steps 844 --schedule-steps 4220 --warmup-steps 60 --batch 64 \
    --eval-steps 100,200,300,422,633,844 --seed $seed --save-checkpoints \
    --soft-targets $SCORES --soft-name 4b --soft-weight 0.5 \
    > runs/distill.student.seed$seed.out 2>&1 || { log "FAILED student seed=$seed"; exit 1; }
  log "student seed=$seed: done"
done
log "all done"
