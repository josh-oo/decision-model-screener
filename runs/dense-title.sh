#!/bin/bash
# PicoJev on the candidates of the dense search WITHOUT HyDE (user 2026-12-16; FINDINGS 85): review title through the
# MedCPT Query Encoder -> top 50,000 of all of PubMed per review (FINDINGS 84), 20 intervention test reviews. Only the
# query of the dense search changes (text and encoder); same models, scorer (scripts/score_vllm.py), K and row builder
# as runs/dense-cont.sh and runs/dense-9b-cont.sh. Thresholds come from the Boolean val scores, so val is not scored.
# Rows: DENSE_QUERY=title DENSE_SPLITS=test .venv/bin/python scripts/dense_search.py rows  -> data/dense_title/
# Two lanes (GPU 0 and 1): the three 0.8B seeds first (half of the reviews per GPU), then the 9B per review
# (mkdir lock). About 1M records per model; ~4 h for the 0.8B seeds, ~4 h for the 9B on both GPUs.
# Output: runs/final/<run>/vllm_dense_title/dense_test_<review>_scores.jsonl
#   setsid nohup bash runs/dense-title.sh > runs/dense-title.nohup 2>&1 &      log: runs/dense-title.log
set -uo pipefail
cd "$(dirname "$0")/.."
ROOT=$PWD; LOG=runs/dense-title.log; LOCK=runs/dense-title.locks
log() { echo "$(date '+%F %T') $1" >> $LOG; }
export SCREENER_DATA=$ROOT/data/dense_title SCREENER_RUNS=$ROOT/runs/final ONEJEV=$ROOT/external/OneJev
export CUDA_DEVICE_ORDER=PCI_BUS_ID
mkdir -p $LOCK
SPLITS=($(ls data/dense_title/rows/benchmark/ | grep '^dense_test_' | grep -v meta | sed 's/\.jsonl$//' | sort))
[ ${#SPLITS[@]} -eq 20 ] || { log "expected 20 test splits, found ${#SPLITS[@]}: nothing scored"; exit 1; }
RUN9=9B_cochrane_lr0.0001_dta_cont_seed1
lane() { local gpu=$1 half=() i
  until [ -z "$(nvidia-smi -i $gpu --query-compute-apps=pid --format=csv,noheader)" ]; do sleep 60; done
  log "lane GPU $gpu start"
  for i in "${!SPLITS[@]}"; do [ $((i % 2)) -eq $gpu ] && half+=("${SPLITS[$i]}"); done
  for seed in 1 2 3; do   # 0.8B: half of the reviews per GPU, one model load per seed
    run=0.8B_cochrane_lr0.0001_dta_cont_seed$seed
    CUDA_VISIBLE_DEVICES=$gpu ~/.venvs/vllm/bin/python scripts/score_vllm.py $run --splits "${half[@]}" --tag _dense_title \
      >> runs/dense-title.gpu$gpu.log 2>&1 && log "$run done (GPU $gpu, ${#half[@]} reviews)" || log "$run FAILED (GPU $gpu)"
  done
  for s in "${SPLITS[@]}"; do   # 9B: next unscored review
    mkdir $LOCK/$s 2>/dev/null || continue
    CUDA_VISIBLE_DEVICES=$gpu ~/.venvs/vllm/bin/python scripts/score_vllm.py $RUN9 --splits $s --tag _dense_title \
      >> runs/dense-title.gpu$gpu.log 2>&1 && log "$RUN9 $s done (GPU $gpu)" || log "$RUN9 $s FAILED (GPU $gpu)"
  done
  log "lane GPU $gpu done"
}
log "queued (${#SPLITS[@]} test reviews, 4 models)"
lane 0 & lane 1 & wait
log "all done"
