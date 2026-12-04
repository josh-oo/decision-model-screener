#!/bin/bash
# TREC CT decision models vs rerankers on the 2022 test year only (user, 2026-12-01: score test only, choose nothing).
# Replaces runs/trec-ct.sh (stopped). Every model scores the 35,394 judged 2022 pairs once; rerankers with both fixed
# instructions, both reported (no selection). 2021 scores from the earlier check stay on disk but are not used.
#   setsid nohup bash runs/trec-ct-test.sh > runs/trec-ct-test.nohup 2>&1 &      log: runs/trec-ct.log
set -uo pipefail
cd "$(dirname "$0")/.."
ROOT=$PWD; LOG=runs/trec-ct.log
log() { echo "$(date -u '+%F %T') UTC $1" >> $LOG; }
export SCREENER_DATA=$ROOT/data/release SCREENER_RUNS=$ROOT/runs/final ONEJEV=$ROOT/external/OneJev HF_HUB_OFFLINE=1
export CUDA_DEVICE_ORDER=PCI_BUS_ID CUDA_VISIBLE_DEVICES=0
PY=~/.venvs/vllm/bin/python
score() { local name=$3; log "start $name 2022"
          $PY scripts/score_trec_ct.py "$@" --years 2022 >> runs/trec-ct.$name.log 2>&1 && log "$name done" || log "$name FAILED"; }
while pgrep -f "scripts/score_trec_ct.py" > /dev/null; do sleep 30; done   # dec_base_4B from the stopped run
while [ -n "$(nvidia-smi -i 0 --query-compute-apps=pid --format=csv,noheader)" ]; do sleep 60; done
log "GPU 0 free; test-only run"

FT=runs/final; CONT=cochrane_lr0.0001_dta_cont
DEC=("$FT/base_0.8B_seed0 dec_base_0.8B" "$FT/0.8B_${CONT}_seed1 dec_ft_0.8B_seed1" "$FT/0.8B_${CONT}_seed2 dec_ft_0.8B_seed2"
     "$FT/0.8B_${CONT}_seed3 dec_ft_0.8B_seed3" "$FT/base_4B_seed0 dec_base_4B" "$FT/4B_${CONT}_seed1 dec_ft_4B"
     "$FT/base_9B_seed0 dec_base_9B" "$FT/9B_${CONT}_seed1 dec_ft_9B")
RF=runs/reranker_ft; MERGED=stage2cont/merged
RR=("data/models/Qwen3-Reranker-0.6B rr_zs_0.6B" "$RF/qwen3-reranker-0.6b-ft_seed1/$MERGED rr_ft_0.6B_seed1"
    "$RF/qwen3-reranker-0.6b-ft_seed2/$MERGED rr_ft_0.6B_seed2" "$RF/qwen3-reranker-0.6b-ft_seed3/$MERGED rr_ft_0.6B_seed3"
    "data/models/Qwen3-Reranker-4B rr_zs_4B" "$RF/qwen3-reranker-4b-ft_seed1/$MERGED rr_ft_4B"
    "data/models/Qwen3-Reranker-8B rr_zs_8B" "$RF/qwen3-reranker-8b-ft_seed1/$MERGED rr_ft_8B")
# a model whose 2022 scores exist is skipped by score_trec_ct.py
for x in "${DEC[@]}"; do set -- $x; score decision $1 $2; done
for x in "${RR[@]}"; do set -- $x
  for task in relevant eligible; do score reranker $1 $2_$task --task $task; done
done
.venv/bin/python scripts/trec_ct_report.py >> $LOG 2>&1 && log "2022 report written" || log "2022 report FAILED"
log "all done"
