#!/bin/bash
# After the watcher finishes: give the entry-21 run the same files as the Unsloth runs (scripts/onejev_run_files.py).
cd /home/josh/experiments/decision-model-screener
until grep -q "all done" runs/onejev-slot.log; do sleep 60; done
.venv/bin/python scripts/onejev_run_files.py --run OneJev-0.8B__plus-cochrane-train_neg1__slot-causal__lora16__seed1 --data review-criteria__record-title+abstract__label-abstract_else_final__train-neg1__plus-cochrane-train_neg1__slot --model /home/josh/.cache/huggingface/hub/models--OmniJev--OneJev-0.8B/snapshots/c02e305b430b56c1e82f9675ba8c293a22646891 >> runs/onejev-slot.eval.out 2>&1   && echo "$(date '+%F %T') run files written (Unsloth layout)" >> runs/onejev-slot.log
