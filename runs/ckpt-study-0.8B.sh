#!/bin/bash
# 0.8B checkpoint study (user, 2026-11-27): does choosing the stage-1 checkpoint on val beat the last one after stage 2,
# or does stage 2 recover it anyway? Final recipe (stage 1 lr 1e-4, stage 2 lr 1e-4, 71 DTA topics 1:1), seeds 1-3,
# in runs/final/ckpt-study (new stage-1 runs: the existing ones saved no intermediate checkpoints).
#   stage 1 saves and scores val every 441 steps (441 ... 2205) + the last step; 2_train.ipynb also runs stage 2 from
#   the last step; then stage 2 from each saved checkpoint (scripts/ckpt_select.py stage2from). 15 extra stage-2 runs.
# Both GPUs take jobs from one list (claimed by mkdir): GPU 0 after the 4B (night queue), GPU 1 after the 9B.
# At the end: scripts/ckpt_study.py -> runs/final/ckpt-study/summary.txt
#   setsid nohup bash runs/ckpt-study-0.8B.sh > runs/ckpt-study-0.8B.nohup 2>&1 &      log: runs/final-retrain.log
set -uo pipefail
cd "$(dirname "$0")/.."
ROOT=$PWD; LOG=runs/final-retrain.log; S=runs/final/ckpt-study; C=$S/.claims
log() { echo "$(date '+%F %T') $1" >> $LOG; }
export SCREENER_DATA=$ROOT/data/release SCREENER_RUNS=$ROOT/$S ONEJEV=$ROOT/external/OneJev
export CUDA_DEVICE_ORDER=PCI_BUS_ID PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True
mkdir -p $C $S/notebooks
STEPS="441 882 1323 1764 2205"

JOBS=(); for s in 1 2 3; do JOBS+=("stage1 $s"); done
for s in 1 2 3; do for st in $STEPS; do JOBS+=("from $s $st"); done; done

run_job() { local gpu=$1 kind=$2 s=$3 st=${4:-}
  case $kind in
    stage1) (cd release/notebooks && $ROOT/.venv/bin/papermill -k python3 2_train.ipynb \
               "$ROOT/$S/notebooks/2_train_0.8B_seed$s.ipynb" -p gpu $gpu -p size 0.8B -p seed $s -p stage1_lr 1e-4 \
               -p save_every 441 -p eval_every 441 > "$ROOT/$S/notebooks/stage1_seed$s.log" 2>&1) ;;
    from)   local a=$S/0.8B_cochrane_lr0.0001_seed$s/adapter-step$st/adapter_model.safetensors
            until [ -f $a ]; do
              [ -f $C/stage1_$s/failed ] && return 1; sleep 120; done; sleep 60
            CUDA_VISIBLE_DEVICES=$gpu .venv/bin/python scripts/ckpt_select.py stage2from \
              0.8B_cochrane_lr0.0001_seed$s 0.8B $st $s > $S/notebooks/from_seed${s}_step$st.log 2>&1 ;;
  esac
}

lane() { local gpu=$1
  for job in "${JOBS[@]}"; do
    set -- $job; local id="${1}_${2}${3:+_$3}"
    mkdir $C/$id 2>/dev/null || continue
    log "ckpt-study GPU $gpu: $job start"
    if run_job $gpu "$@"; then touch $C/$id/done; log "ckpt-study GPU $gpu: $job done"
    else touch $C/$id/failed; log "ckpt-study GPU $gpu: $job FAILED"; fi
  done
}
log "ckpt-study 0.8B queued (GPU 0 after 4B_lr1e-4_seed1, GPU 1 after 9B_lr1e-4_seed1)"
{ until grep -qE "4B_lr1e-4_seed1 (done|FAILED)" $LOG; do sleep 120; done; lane 0; } &
{ until grep -qE "9B_lr1e-4_seed1 (done|FAILED)" $LOG; do sleep 120; done; lane 1; } &
wait
.venv/bin/python scripts/ckpt_study.py $S > $S/summary.txt 2>&1 && log "ckpt-study done: $S/summary.txt" \
  || log "ckpt-study analysis FAILED ($S/summary.txt)"
