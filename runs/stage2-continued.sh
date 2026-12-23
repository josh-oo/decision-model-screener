#!/bin/bash
# Continued-adapter check (user, 2026-11-29): instead of reranker seed 3, once reranker seeds 1 and 2 are trained and
# val-scored, run stage 2 of the final 0.8B with the stage-1 adapter continued (scripts/stage2_continued.py), seeds
# 1-3, val only (PyTorch at the end of training as the final runs, then merged + vLLM val as runs/final/*/vllm).
# Reranker seed 3 is not run here (lane of runs/reranker-ft.sh stopped before it); seed 2's val scoring is done here.
#   GPU 0: pilot (5 steps), seed 1, seed 3; GPU 1: reranker seed 2 val scoring, seed 2.
#   setsid nohup bash runs/stage2-continued.sh > runs/final/logs/stage2-continued.nohup 2>&1 &   log: runs/final/logs/stage2-continued.log
set -uo pipefail
cd "$(dirname "$0")/.."
ROOT=$PWD; LOG=runs/final/logs/stage2-continued.log
log() { echo "$(date '+%F %T') $1" >> $LOG; }
export SCREENER_DATA=$ROOT/data/release SCREENER_RUNS=$ROOT/runs/final ONEJEV=$ROOT/external/OneJev HF_HUB_OFFLINE=1
export CUDA_DEVICE_ORDER=PCI_BUS_ID PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True
free_gpu() { until [ -z "$(nvidia-smi -i $1 --query-compute-apps=pid --format=csv,noheader)" ]; do sleep 60; done; }

lane1_reranker() {   # what runs/reranker-ft.sh would have done after training seed 2
  while pgrep -f "train_reranker.py --seed 2" > /dev/null; do sleep 60; done
  local name=qwen3-reranker-0.6b-ft_seed2
  [ -f runs/reranker_ft/$name/stage2/merged/config.json ] || { log "reranker seed 2 not trained: FAILED"; return 1; }
  echo "$(date '+%F %T') GPU 1 val scoring seed 2 (runs/stage2-continued.sh)" >> runs/reranker_ft/logs/run.log
  CUDA_VISIBLE_DEVICES=1 ~/.venvs/vllm/bin/python scripts/score_baseline_vllm.py reranker \
    runs/reranker_ft/$name/stage2/merged $name --splits val > runs/reranker_ft/logs/score_seed2.log 2>&1 \
    && echo "$(date '+%F %T') seed 2 val done" >> runs/reranker_ft/logs/run.log \
    || echo "$(date '+%F %T') seed 2 val scoring FAILED" >> runs/reranker_ft/logs/run.log
}

cont() { local gpu=$1 s=$2 run=0.8B_cochrane_lr0.0001_dta_cont_seed$2
  free_gpu $gpu
  log "GPU $gpu train $run"
  CUDA_VISIBLE_DEVICES=$gpu .venv/bin/python scripts/stage2_continued.py --seed $s > runs/final/logs/stage2-continued.seed$s.log 2>&1 \
    || { log "$run FAILED"; return 1; }
  log "GPU $gpu vLLM val $run"
  CUDA_VISIBLE_DEVICES=$gpu ~/.venvs/vllm/bin/python scripts/score_vllm.py $run --splits val >> runs/final/logs/stage2-continued.seed$s.log 2>&1 \
    && log "$run done" || log "$run vLLM val FAILED"
}

OK=runs/final/logs/stage2-continued.pilot_ok BAD=runs/final/stage2-continued.pilot_failed
rm -f $OK $BAD
lane0() {
  # seed 1's train + val scoring run in runs/reranker-ft.sh's GPU-0 lane
  while pgrep -f "train_reranker.py --seed 1" > /dev/null || ! grep -q -E "seed 1 (val|train FAILED)" runs/reranker_ft/logs/run.log; do sleep 60; done
  free_gpu 0
  log "GPU 0 pilot"
  if CUDA_VISIBLE_DEVICES=0 .venv/bin/python scripts/stage2_continued.py --seed 1 --pilot > runs/final/logs/stage2-continued.pilot.log 2>&1; then
    rm -rf runs/final/0.8B_cochrane_lr0.0001_dta_cont_seed1_pilot; touch $OK; log "pilot ok"
  else touch $BAD; log "pilot FAILED, see runs/final/logs/stage2-continued.pilot.log"; return 1; fi
  cont 0 1; cont 0 3
}
lane1() {
  lane1_reranker
  until [ -f $OK ] || [ -f $BAD ]; do sleep 30; done
  [ -f $OK ] && cont 1 2
}
log "queued: waits for reranker seeds 1 and 2"
lane0 & P0=$!; lane1 & P1=$!
wait $P0 $P1
log "all done"
