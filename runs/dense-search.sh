#!/bin/bash
# Search without a Boolean query (paper/NOTES.md; frozen 2026-11-28 by the user): Llama-3.3-70B HyDE -> MedCPT over
# PubMed -> top 50k per review -> final 0.8B (seeds 1-3, last checkpoint) in vLLM. 17 val + 20 test Intervention reviews;
# test scored once with this frozen setting, the reading cutoff is fitted on val only (scripts/dense_search.py report).
# Rows from `scripts/dense_search.py rows` (data/dense/rows/benchmark/dense_<split>_<review>.jsonl, one split per
# review). Scorer: scripts/score_vllm.py unchanged (fp32 readout, prefix cache reset per review, timed per review).
# GPU 1 only (GPU 0 busy with the user's LGAR run). About 37 x 50k = 1.85M records per seed, ~2 h per seed.
# Output: runs/final/<run>/vllm_dense/dense_<split>_<review>_scores.jsonl, speed_reviews.jsonl, speed.jsonl
#   setsid nohup bash runs/dense-search.sh > runs/dense-search.nohup 2>&1 &      log: runs/dense-search.log
set -uo pipefail
cd "$(dirname "$0")/.."
ROOT=$PWD; LOG=runs/dense-search.log
log() { echo "$(date '+%F %T') $1" >> $LOG; }
export SCREENER_DATA=$ROOT/data/dense SCREENER_RUNS=$ROOT/runs/final ONEJEV=$ROOT/external/OneJev
export CUDA_DEVICE_ORDER=PCI_BUS_ID CUDA_VISIBLE_DEVICES=1
log "queued (session 2026-11-28): waits for the rows (results/dense_search/rows.log) and a free GPU 1, then ~6 h on GPU 1"
until grep -q "check vs benchmark" results/dense_search/rows.log; do
  pgrep -f "dense_search.py rows" > /dev/null || { log "rows build ended without its check line: FAILED, nothing scored"; exit 1; }
  sleep 30
done
until [ -z "$(nvidia-smi -i 1 --query-compute-apps=pid --format=csv,noheader)" ]; do sleep 60; done
SPLITS=$(ls data/dense/rows/benchmark/ | grep -v meta | sed 's/\.jsonl$//' | sort -t_ -k2,2r)   # val first
for s in 1 2 3; do
  run=0.8B_cochrane_lr0.0001_dta_seed$s
  log "start $run ($(echo $SPLITS | wc -w) splits)"
  ~/.venvs/vllm/bin/python scripts/score_vllm.py $run --splits $SPLITS --tag _dense >> runs/dense-search.$run.log 2>&1 \
    && log "$run done" || log "$run FAILED (runs/dense-search.$run.log)"
done
log "all done"
