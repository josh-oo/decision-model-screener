#!/bin/bash
# SYNERGY+ test split (23 reviews, 115,054 records; rows: scripts/synergy_test_rows.py) scored with the frozen final
# models and their untrained bases (user, 2026-12-03), size by size: 0.8B (base, seeds 1-3), 4B (base, seed 1),
# 9B (base, seed 1). Scorer scripts/score_vllm.py unchanged (timed per review). Frozen models: scored once; a run with
# scores is skipped, so a restart continues. One GPU (GPU, default 0), waits until it is free.
# Labels: post-full-text for all 23 reviews, title/abstract for 12. 751 records are training papers of the final
# models (meta "leak"; results/synergy_test/leakage.json).
# Output: runs/final/<run>/vllm_synergy/synergy_test_scores.jsonl, speed_reviews.jsonl, speed.jsonl
#   setsid nohup bash runs/synergy-test.sh > runs/synergy-test.nohup 2>&1 &     log: runs/synergy-test.log
set -uo pipefail
cd "$(dirname "$0")/.."
ROOT=$PWD; LOG=runs/synergy-test.log; GPU=${GPU:-0}
log() { echo "$(date -u '+%F %T') UTC $1" >> $LOG; }
export SCREENER_DATA=$ROOT/data/synergy_test SCREENER_RUNS=$ROOT/runs/final ONEJEV=$ROOT/external/OneJev
export CUDA_DEVICE_ORDER=PCI_BUS_ID CUDA_VISIBLE_DEVICES=$GPU HF_HUB_OFFLINE=1
for run in base_0.8B_seed0 0.8B_cochrane_lr0.0001_dta_cont_seed{1,2,3} \
           base_4B_seed0 4B_cochrane_lr0.0001_dta_cont_seed1 \
           base_9B_seed0 9B_cochrane_lr0.0001_dta_cont_seed1; do
  until [ -z "$(nvidia-smi -i $GPU --query-compute-apps=pid --format=csv,noheader)" ]; do sleep 60; done
  log "start $run"
  ~/.venvs/vllm/bin/python scripts/score_vllm.py $run --splits synergy_test --tag _synergy >> runs/synergy-test.$run.log 2>&1 \
    && log "$run done" || log "$run FAILED (runs/synergy-test.$run.log)"
done
log "all done"
