#!/bin/bash
# 0.8B on SYNERGY+ (92 reviews) + Cochrane, 1 epoch with the learning rate decaying to 0 (FINDINGS recipe):
# 2344 steps = 149,998 requests / batch 64, --schedule-steps = --max-steps. Otherwise identical to runs/cochrane.sh,
# so the schedule/length is the only change. Micro-batch 16 x 4 accumulation, effective batch 64.
# Queued after runs/cochrane.sh. Log: runs/cochrane-1ep.log
cd /home/josh/experiments/decision-model-screener
LOG=runs/cochrane-1ep.log
log() { echo "$(date '+%F %T') $*" >> $LOG; }
REQ=review-criteria__record-title+abstract__label-abstract_else_final__train-neg1__plus-cochrane-train_neg1

log "waiting for cochrane to finish"
until grep -qE "all done|FAILED" runs/cochrane.log; do sleep 60; done
grep -q FAILED runs/cochrane.log && { log "FAILED: runs/cochrane.sh failed, not starting"; exit 1; }
for i in $(seq 30); do   # up to 30 min for GPU 1 to be released; never touch other processes
  nvidia-smi --id=1 --query-compute-apps=pid --format=csv,noheader | grep -q . || break
  sleep 60
done
if nvidia-smi --id=1 --query-compute-apps=pid --format=csv,noheader | grep -q .; then
  log "FAILED: GPU 1 still in use"; exit 1
fi
log "GPU 1 free, starting"
for seed in 1 2 3; do
  log "seed=$seed: start"
  .venv/bin/python scripts/train_decision_model.py --requests $REQ --model unsloth/Qwen3.5-0.8B \
    --max-steps 2344 --schedule-steps 2344 --warmup-steps 60 --batch 16 \
    --eval-steps 200,422,844,1266,1758,2344 --seed $seed --save-checkpoints \
    > runs/cochrane-1ep.seed$seed.out 2>&1 || { log "FAILED seed=$seed"; exit 1; }
  log "seed=$seed: done"
done
log "all done"
