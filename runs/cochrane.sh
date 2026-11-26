#!/bin/bash
# 0.8B on SYNERGY+ (92 reviews) + Cochrane (3,436 reviews), labels only; otherwise identical to runs/seeds-warmup.sh
# (FINDINGS entry 13), so the training data is the only change. 844 steps = 0.36 epochs of the combined set.
# Micro-batch 16 x 4 accumulation (Cochrane inputs are about twice as long); effective batch 64 as before.
# Queued after runs/label-smoothing.sh. Log: runs/cochrane.log
cd /home/josh/experiments/decision-model-screener
LOG=runs/cochrane.log
log() { echo "$(date '+%F %T') $*" >> $LOG; }
REQ=review-criteria__record-title+abstract__label-abstract_else_final__train-neg1__plus-cochrane-train_neg1

log "waiting for label-smoothing to finish"
until grep -qE "all done|FAILED" runs/label-smoothing.log; do sleep 60; done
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
    --max-steps 844 --schedule-steps 4220 --warmup-steps 60 --batch 16 \
    --eval-steps 100,200,300,422,633,844 --seed $seed --save-checkpoints \
    > runs/cochrane.seed$seed.out 2>&1 || { log "FAILED seed=$seed"; exit 1; }
  log "seed=$seed: done"
done
log "all done"
