#!/bin/bash
# Checkpoint selection for the 4B and 9B final runs (user, 2026-11-27; rule in scripts/ckpt_select.py).
# Both GPUs take jobs from one list in order (a job is claimed by mkdir, so each runs once):
#   score every saved 9B stage-1 adapter (352 ... 2112) -> stage 2 from the best 9B checkpoint
#   -> score every saved 4B stage-1 adapter -> stage 2 from the best 4B checkpoint -> final choice 9B, 4B
# GPU 0 joins after 4B_lr1e-4_seed1 (night queue), GPU 1 after 9B_lr1e-4_seed1.
#   setsid nohup bash runs/ckpt-select.sh > runs/ckpt-select.nohup 2>&1 &      log: runs/final-retrain.log
set -uo pipefail
cd "$(dirname "$0")/.."
ROOT=$PWD; LOG=runs/final-retrain.log; C=runs/final/.claims
log() { echo "$(date '+%F %T') $1" >> $LOG; }
export SCREENER_DATA=$ROOT/data/release SCREENER_RUNS=$ROOT/runs/final ONEJEV=$ROOT/external/OneJev
export CUDA_DEVICE_ORDER=PCI_BUS_ID PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True
mkdir -p $C runs/final/notebooks
R9=runs/final/9B_cochrane_lr0.0001_seed1; R4=runs/final/4B_cochrane_lr0.0001_seed1
finished() { [ -f $C/$1/done ] || [ -f $C/$1/failed ]; }
stage1_done() { grep -q '"event": "done"' $1/log.jsonl 2>/dev/null && [ -d $1/adapter ]; }

JOBS=(); for s in 352 704 1056 1408 1760 2112; do JOBS+=("score 9B $s"); done; JOBS+=("stage2 9B")
for s in 352 704 1056 1408 1760 2112; do JOBS+=("score 4B $s"); done; JOBS+=("stage2 4B" "final 9B" "final 4B")

ready() {  # block until the job's inputs exist
  local kind=$1 size=$2 step=${3:-}; local run=runs/final/${size}_cochrane_lr0.0001_seed1
  case $kind in
    score)  until [ -f $run/adapter-step$step/adapter_model.safetensors ]; do sleep 120; done; sleep 120 ;;
    stage2) until stage1_done $run; do sleep 120; done
            for s in 352 704 1056 1408 1760 2112; do until finished "score_${size}_$s"; do sleep 60; done; done ;;
    final)  until finished "stage2_$size" && grep -qE "${size}_lr1e-4_seed1 (done|FAILED)" $LOG; do sleep 120; done ;;
  esac
}

lane() { local gpu=$1
  for job in "${JOBS[@]}"; do
    set -- $job; local id="${1}_${2}${3:+_$3}"
    mkdir $C/$id 2>/dev/null || continue
    ready "$@"
    log "ckpt-select GPU $gpu: $job start"
    if CUDA_VISIBLE_DEVICES=$gpu .venv/bin/python scripts/ckpt_select.py "$1" \
         $([ "$1" = final ] && echo "$2" || echo "${2}_cochrane_lr0.0001_seed1 $2") ${3:-} \
         >> runs/final/notebooks/ckpt_$id.log 2>&1; then
      touch $C/$id/done; log "ckpt-select GPU $gpu: $job done"
    else
      touch $C/$id/failed; log "ckpt-select GPU $gpu: $job FAILED (runs/final/notebooks/ckpt_$id.log)"
    fi
  done
}
log "ckpt-select queued (waits for the 4B / 9B runs of the night queue)"
{ until grep -qE "4B_lr1e-4_seed1 (done|FAILED)" $LOG; do sleep 120; done; lane 0; } &
{ until grep -qE "9B_lr1e-4_seed1 (done|FAILED)" $LOG; do sleep 120; done; lane 1; } &
wait
log "ckpt-select done: runs/final/selection_{9B,4B}.json"
