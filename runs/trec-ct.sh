#!/bin/bash
# TREC CT decision models vs rerankers (paper/NOTES.md 2026-12-01). All 71,226 judged pairs, GPU 0, small models first.
# Pilot: runs/trec-ct-pilot.sh. 2021 = development year, 2022 = test (each frozen model scores it once).
# 1. Decision models (one fixed prompt, nothing chosen): both years.
# 2. Rerankers: 2021 with both instructions; scripts/trec_ct_report.py --year 2021 picks one per model (MAIN metric);
#    2022 with that instruction only.
# 3. Reports for both years.
#   setsid nohup bash runs/trec-ct.sh > runs/trec-ct.nohup 2>&1 &      log: runs/trec-ct.log
set -uo pipefail
cd "$(dirname "$0")/.."
ROOT=$PWD; LOG=runs/trec-ct.log
log() { echo "$(date -u '+%F %T') UTC $1" >> $LOG; }
export SCREENER_DATA=$ROOT/data/release SCREENER_RUNS=$ROOT/runs/final ONEJEV=$ROOT/external/OneJev HF_HUB_OFFLINE=1
export CUDA_DEVICE_ORDER=PCI_BUS_ID CUDA_VISIBLE_DEVICES=${GPU:-0}
PY=~/.venvs/vllm/bin/python
score() { local name=$3; log "start $name ${*: -1}"
          $PY scripts/score_trec_ct.py "$@" >> runs/trec-ct.$name.log 2>&1 && log "$name done" || log "$name FAILED"; }
while [ -n "$(nvidia-smi -i ${GPU:-0} --query-compute-apps=pid --format=csv,noheader)" ]; do sleep 60; done
log "GPU ${GPU:-0} free"

FT=runs/final; CONT=cochrane_lr0.0001_dta_cont
DEC=("$FT/base_0.8B_seed0 dec_base_0.8B" "$FT/0.8B_${CONT}_seed1 dec_ft_0.8B_seed1" "$FT/0.8B_${CONT}_seed2 dec_ft_0.8B_seed2"
     "$FT/0.8B_${CONT}_seed3 dec_ft_0.8B_seed3" "$FT/base_4B_seed0 dec_base_4B" "$FT/4B_${CONT}_seed1 dec_ft_4B"
     "$FT/base_9B_seed0 dec_base_9B" "$FT/9B_${CONT}_seed1 dec_ft_9B")
RF=runs/reranker_ft; MERGED=stage2cont/merged
RR=("data/models/Qwen3-Reranker-0.6B rr_zs_0.6B" "$RF/qwen3-reranker-0.6b-ft_seed1/$MERGED rr_ft_0.6B_seed1"
    "$RF/qwen3-reranker-0.6b-ft_seed2/$MERGED rr_ft_0.6B_seed2" "$RF/qwen3-reranker-0.6b-ft_seed3/$MERGED rr_ft_0.6B_seed3"
    "data/models/Qwen3-Reranker-4B rr_zs_4B" "$RF/qwen3-reranker-4b-ft_seed1/$MERGED rr_ft_4B"
    "data/models/Qwen3-Reranker-8B rr_zs_8B" "$RF/qwen3-reranker-8b-ft_seed1/$MERGED rr_ft_8B")

for x in "${DEC[@]}"; do set -- $x; score decision $1 $2 --years 2021 2022; done
for x in "${RR[@]}"; do set -- $x
  for task in relevant eligible; do score reranker $1 $2_$task --task $task --years 2021; done
done
.venv/bin/python scripts/trec_ct_report.py --year 2021 >> $LOG 2>&1 || { log "2021 report FAILED"; exit 1; }
for x in "${RR[@]}"; do set -- $x
  task=$(.venv/bin/python -c "
import json, sys; c = json.load(open('results/trec_ct/reranker_task.json')); n = sys.argv[1]
key = {'rr_zs': 'reranker zero-shot', 'rr_ft': 'reranker fine-tuned'}[n[:5]] + ' ' + n.split('_')[2]
print(c[key])" $2) || { log "no instruction chosen for $2"; continue; }
  score reranker $1 $2_$task --task $task --years 2022
done
.venv/bin/python scripts/trec_ct_report.py --year 2022 >> $LOG 2>&1 && log "2022 report written" || log "2022 report FAILED"
log "all done"
