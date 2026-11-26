#!/bin/bash
# Ceiling run: Qwen3.5-9B on SYNERGY+ (92 reviews) + Cochrane, 1 epoch (2,344 steps), learning rate decaying to 0,
# report the last checkpoint. Same data and schedule as the 0.8B runs of runs/cochrane-1ep.sh (FINDINGS entry 18);
# model size is the only change: micro-batch 16 x 4 accumulation (effective batch 64), eval steps and seeds as there.
# Waits without a time limit until no process is on GPU 1; never touches other processes. Log: runs/qwen9b-cochrane.log
cd /home/josh/experiments/decision-model-screener
LOG=runs/qwen9b-cochrane.log
log() { echo "$(date '+%F %T') $*" >> $LOG; }
SEEDS="${SEEDS:-1 2 3}"
REQ=review-criteria__record-title+abstract__label-abstract_else_final__train-neg1__plus-cochrane-train_neg1

log "waiting for the 9B download"
until grep -q "^OK" runs/qwen9b.download.out 2>/dev/null; do
  if ! tmux has-session -t dl9b 2>/dev/null && ! grep -q "^OK" runs/qwen9b.download.out; then log "FAILED: download"; exit 1; fi
  sleep 60
done
log "waiting for GPU 1 to be free"
while nvidia-smi --id=1 --query-compute-apps=pid --format=csv,noheader | grep -q .; do sleep 60; done
sleep 120   # make sure it stays free (no job about to start)
while nvidia-smi --id=1 --query-compute-apps=pid --format=csv,noheader | grep -q .; do sleep 60; done
log "GPU 1 free, starting"
for seed in $SEEDS; do
  log "seed=$seed: start"
  .venv/bin/python scripts/train_decision_model.py --requests $REQ --model unsloth/Qwen3.5-9B \
    --max-steps 2344 --schedule-steps 2344 --warmup-steps 60 --batch 16 \
    --eval-steps 200,422,844,1266,1758,2344 --seed $seed --save-checkpoints \
    > runs/qwen9b-cochrane.seed$seed.out 2>&1 || { log "FAILED seed=$seed: $(tail -1 runs/qwen9b-cochrane.seed$seed.out)"; exit 1; }
  log "seed=$seed: done"
done
log "all done"
