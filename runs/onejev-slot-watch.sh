#!/bin/bash
# Scores the entry-21 run on val while it trains (replaces the scoring loop at the end of runs/onejev-slot.sh):
# step 0 at once, each adapter-stepN as soon as it is saved, the final adapter when training is done. GPU 0, next to
# the training. Log: runs/onejev-slot.log
set -u
cd /home/josh/experiments/decision-model-screener
M=$HOME/.cache/huggingface/hub/models--OmniJev--OneJev-0.8B/snapshots/c02e305b430b56c1e82f9675ba8c293a22646891
DN=review-criteria__record-title+abstract__label-abstract_else_final__train-neg1__plus-cochrane-train_neg1__slot
RUNN=OneJev-0.8B__plus-cochrane-train_neg1__slot-causal__lora16__seed1
R=runs/$RUNN
LOG=runs/onejev-slot.log

score() {  # step, adapter dir or empty
  [ -e $R/val_scores/step-$(printf %06d $1).jsonl ] && return
  .venv/bin/python scripts/score_onejev.py --run $RUNN --data $DN --model $M ${2:+--adapter $2} --step $1 --gpu 0 \
    >> runs/onejev-slot.eval.out 2>&1 && echo "$(date '+%F %T') eval step $1: done" >> $LOG \
    || echo "$(date '+%F %T') eval step $1: FAILED" >> $LOG
}

echo "$(date '+%F %T') watcher: start (scoring during training)" >> $LOG
score 0
while true; do
  for a in $(ls -d $R/adapter-step* 2>/dev/null | sort -V); do
    [ -e $a/adapter_model.safetensors ] && { sleep 20; score $(basename $a | sed 's/adapter-step//') $a; }
  done
  if grep -q '"event": "done"' $R/log.jsonl 2>/dev/null; then
    echo "$(date '+%F %T') train: done" >> $LOG
    score $(grep -o '"steps": [0-9]*' $R/log.jsonl | tail -1 | grep -o '[0-9]*') $R/adapter
    break
  fi
  if ! pgrep -u joshua -f "train[.]sft" > /dev/null; then
    echo "$(date '+%F %T') train: process gone without a done event (FAILED?)" >> $LOG
    break
  fi
  sleep 60
done
echo "$(date '+%F %T') all done" >> $LOG
