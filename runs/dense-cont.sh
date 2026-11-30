#!/bin/bash
# Redo of runs/dense-search.sh with the continued-adapter models (recipe 2026-11-29, FINDINGS 46; paper TODO in
# results.tex "Screening without a Boolean query"). Only the model changes: same rows (data/dense/rows/benchmark, K = 50k,
# Llama-3.3-70B HyDE -> MedCPT), same scorer scripts/score_vllm.py, 17 val + 20 test Intervention reviews, test scored
# once per frozen model. Seeds 1-3 of 0.8B_cochrane_lr0.0001_dta_cont_seed<s>, GPU 1 (~2.5 h per seed).
# Output: runs/final/<run>/vllm_dense/
#   setsid nohup bash runs/dense-cont.sh > runs/dense-cont.nohup 2>&1 &      log: runs/dense-cont.log
set -uo pipefail
cd "$(dirname "$0")/.."
ROOT=$PWD; LOG=runs/dense-cont.log
log() { echo "$(date '+%F %T') $1" >> $LOG; }
export SCREENER_DATA=$ROOT/data/dense SCREENER_RUNS=$ROOT/runs/final ONEJEV=$ROOT/external/OneJev
export CUDA_DEVICE_ORDER=PCI_BUS_ID CUDA_VISIBLE_DEVICES=1
until [ -z "$(nvidia-smi -i 1 --query-compute-apps=pid --format=csv,noheader)" ]; do sleep 60; done
SPLITS=$(ls data/dense/rows/benchmark/ | grep -v meta | sed 's/\.jsonl$//' | sort -t_ -k2,2r)   # val first
for s in 1 2 3; do
  run=0.8B_cochrane_lr0.0001_dta_cont_seed$s
  log "start $run ($(echo $SPLITS | wc -w) splits)"
  ~/.venvs/vllm/bin/python scripts/score_vllm.py $run --splits $SPLITS --tag _dense >> runs/dense-cont.$run.log 2>&1 \
    && log "$run done" || log "$run FAILED (runs/dense-cont.$run.log)"
done
log "all done"
