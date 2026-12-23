#!/bin/bash
# Retrain stage 2 with the continued stage-1 adapter (user, 2026-11-29: the recipe from now on, FINDINGS 45).
# The 0.8B (3 seeds) is done (runs/stage2-continued.sh). Here: GPU 0: 9B seed 1; GPU 1: 4B seed 1, then the stage-2
# lr ablation (0.8B, lr 5e-5, seeds 1-3). Val only (PyTorch at the end of training, then merged + vLLM val).
# Test, dense PubMed scoring and the reranker follow separately.
#   setsid nohup bash runs/retrain-continued.sh > runs/final/logs/retrain-continued.nohup 2>&1 &   log: runs/final/logs/retrain-continued.log
set -uo pipefail
cd "$(dirname "$0")/.."
ROOT=$PWD; LOG=runs/final/logs/retrain-continued.log
log() { echo "$(date '+%F %T') $1" >> $LOG; }
export SCREENER_DATA=$ROOT/data/release SCREENER_RUNS=$ROOT/runs/final ONEJEV=$ROOT/external/OneJev HF_HUB_OFFLINE=1
export CUDA_DEVICE_ORDER=PCI_BUS_ID PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True
free_gpu() { until [ -z "$(nvidia-smi -i $1 --query-compute-apps=pid --format=csv,noheader)" ]; do sleep 60; done; }

cont() { local gpu=$1 size=$2 s=$3 lr2=${4:-1e-4} tag run
  tag=$([ "$lr2" = 1e-4 ] && echo "" || echo "_lr$(python3 -c "print(f'{float(\"$lr2\"):g}')")")
  run=${size}_cochrane_lr0.0001_dta${tag}_cont_seed$s
  free_gpu $gpu
  log "GPU $gpu train $run"
  CUDA_VISIBLE_DEVICES=$gpu .venv/bin/python scripts/stage2_continued.py --size $size --seed $s --lr2 $lr2 > runs/final/logs/retrain-continued.$run.log 2>&1 \
    || { log "$run FAILED"; return 1; }
  log "GPU $gpu vLLM val $run"
  CUDA_VISIBLE_DEVICES=$gpu ~/.venvs/vllm/bin/python scripts/score_vllm.py $run --splits val >> runs/final/logs/retrain-continued.$run.log 2>&1 \
    && log "$run done" || log "$run vLLM val FAILED"
}
(cont 0 9B 1) & P0=$!
(cont 1 4B 1; for s in 1 2 3; do cont 1 0.8B $s 5e-5; done) & P1=$!
wait $P0 $P1
log "all done"
