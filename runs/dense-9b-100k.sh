#!/bin/bash
# Robustness row for the search without a Boolean query (FINDINGS entry 43; pre-declared 2026-11-29 before scoring):
# final 9B (9B_cochrane_lr0.0001_dta_seed1, last checkpoint) on the top 100,000 Llama-HyDE MedCPT candidates of the 20
# test reviews. The frozen setting stays K = 50,000 (its top 50k are a subset, scored identically); the 100k row is
# reported whatever it shows and is not used to choose K.
# Rows: DENSE_K=100000 DENSE_SPLITS=test scripts/dense_search.py rows -> data/dense_k100000/rows/benchmark/.
# Scorer: scripts/score_vllm.py unchanged. Lane 0 (GPU 0): 3,000-record pilot, then 10 reviews; lane 1 (GPU 1): waits for
# runs/clef-only.sh to finish its C seeds and the GPU to be empty, then 10 reviews. ~2M records at ~30 rec/s.
# Output: runs/final/9B_cochrane_lr0.0001_dta_seed1/vllm_dense100k/
#   setsid nohup bash runs/dense-9b-100k.sh > runs/dense-9b-100k.nohup 2>&1 &      log: runs/dense-9b-100k.log
set -uo pipefail
cd "$(dirname "$0")/.."
ROOT=$PWD; LOG=runs/dense-9b-100k.log; RUN=9B_cochrane_lr0.0001_dta_seed1
log() { echo "$(date '+%F %T') $1" >> $LOG; }
export SCREENER_DATA=$ROOT/data/dense_k100000 SCREENER_RUNS=$ROOT/runs/final ONEJEV=$ROOT/external/OneJev
export CUDA_DEVICE_ORDER=PCI_BUS_ID

log "rows (K=100k, test) start"
DENSE_K=100000 DENSE_SPLITS=test .venv/bin/python scripts/dense_search.py rows > runs/dense-9b-100k.rows.log 2>&1 \
  && log "rows done" || { log "rows FAILED (runs/dense-9b-100k.rows.log)"; exit 1; }
SPLITS=($(ls data/dense_k100000/rows/benchmark/ | grep -v meta | sed 's/\.jsonl$//' | sort))
L0=(); L1=(); for i in "${!SPLITS[@]}"; do if (( i % 2 == 0 )); then L0+=(${SPLITS[$i]}); else L1+=(${SPLITS[$i]}); fi; done

lane0() {
  until [ -z "$(nvidia-smi -i 0 --query-compute-apps=pid --format=csv,noheader)" ]; do sleep 60; done
  CUDA_VISIBLE_DEVICES=0 ~/.venvs/vllm/bin/python scripts/score_vllm.py $RUN --splits ${L0[0]} --limit 3000 \
    --tag _dense100k_pilot >> runs/dense-9b-100k.lane0.log 2>&1 \
    && log "pilot done: $(tail -1 runs/final/$RUN/vllm_dense100k_pilot/speed.jsonl | grep -o '"records_per_s": [0-9.]*')" \
    || { log "pilot FAILED (runs/dense-9b-100k.lane0.log)"; return 1; }
  log "lane 0 start (${#L0[@]} reviews)"
  CUDA_VISIBLE_DEVICES=0 ~/.venvs/vllm/bin/python scripts/score_vllm.py $RUN --splits ${L0[@]} --tag _dense100k \
    >> runs/dense-9b-100k.lane0.log 2>&1 && log "lane 0 done" || log "lane 0 FAILED (runs/dense-9b-100k.lane0.log)"
}
lane1() {
  until grep -qE "0.8B_base_dta_seed3 (done|FAILED)" runs/clef-only.log \
        && [ -z "$(nvidia-smi -i 1 --query-compute-apps=pid --format=csv,noheader)" ]; do sleep 60; done
  until [ -f runs/final/$RUN/vllm_dense100k_pilot/speed.jsonl ]; do   # only after the pilot worked
    grep -q "pilot FAILED" $LOG && { log "lane 1 not started (pilot failed)"; return 1; }; sleep 60; done
  log "lane 1 start (${#L1[@]} reviews)"
  CUDA_VISIBLE_DEVICES=1 ~/.venvs/vllm/bin/python scripts/score_vllm.py $RUN --splits ${L1[@]} --tag _dense100k \
    >> runs/dense-9b-100k.lane1.log 2>&1 && log "lane 1 done" || log "lane 1 FAILED (runs/dense-9b-100k.lane1.log)"
}
lane0 & lane1 & wait
log "all done"
