#!/bin/bash
# FINDINGS entry 28: which training data matters? 0.8B slot model (entry 21 recipe), stage 2 = CLEF 2018 DTA (entry 25).
# Started 2026-11-23 (user's request). Settings, 3 seeds each (seed k = stage-1 seed k and stage-2 seed k):
#   A  no stage 1: DTA stage 2 directly on the base OneJev-0.8B
#   B  stage 1 Cochrane only (122,994 rows, 1 epoch)       + DTA stage 2
#   C  stage 1 SYNERGY+ + Cochrane (149,998 rows, 1 epoch) + DTA stage 2  (seed 1 = entries 21 + 25; runs seeds 2, 3)
#   D  stage 1 SYNERGY+ only (27,004 rows, 1 epoch)         + DTA stage 2
# Stage 1 as runs/onejev-slot.sh (lr 2e-4, cosine, 60 warmup steps; warmup-frac rescaled so B and D also warm up for
# ~60 steps), but val scored only at the end and only the final adapter saved (val scoring uses no random state).
# Stage 2 as runs/clef-dta-adapt.sh (8,420 rows, ~120 steps, lr 1e-4, warmup 10%) from the merged stage-1 model,
# val scored at the end. Subsets: scripts/split_stage1_sources.py.
#
#   bash runs/data-ablation.sh lane 0          # GPU 0 lane
#   bash runs/data-ablation.sh lane 1 wait4b   # GPU 1 lane, starts after the 4B KD student (runs/kd-9bdta-resume.sh 4B)
# Both lanes take jobs from runs/data-ablation.jobs (one per line); taken jobs go to runs/data-ablation.taken.
# Log: runs/data-ablation.log; per-job output: runs/data-ablation.<job>.out
set -u
cd /home/josh/experiments/decision-model-screener
LOG=runs/data-ablation.log
JOBS=runs/data-ablation.jobs
TAKEN=runs/data-ablation.taken
log() { echo "$(date '+%F %T') $*" >> $LOG; }
M=$HOME/.cache/huggingface/hub/models--OmniJev--OneJev-0.8B/snapshots/c02e305b430b56c1e82f9675ba8c293a22646891
B=review-criteria__record-title+abstract__label-abstract_else_final__train-neg1__plus-cochrane-train_neg1__slot
DTA=${B}__clefdta2018train

stage1() {  # data-dir name, run name, seed, warmup-frac
  [ -f runs/$2/adapter/adapter_model.safetensors ] && { log "$2: stage 1 exists, skipped"; return 0; }
  [ -d runs/$2 ] && { mkdir -p runs/_aborted; mv runs/$2 runs/_aborted/$2.$(date +%Y%m%d-%H%M); }
  log "$2: stage 1 start (GPU $GPU)"
  .venv/bin/python scripts/train_onejev.py --data $1 --val-every 100000 --no-eval-at-start -- \
    --model $M --train data/processed/onejev/$1/train.jsonl \
    --name $2 --runs-dir runs --device cuda:0 --lr 2e-4 --epochs 1 --max-len 8192 --batch-tokens 16384 \
    --max-rows 64 --accum-rows 64 --lora-r 16 --lora-alpha 16 --lora-dropout 0 --weight-decay 0.01 --warmup-frac $4 \
    --seed $3 --log-every 20 --lora-autocast --no-gradient-checkpointing --save-every 100000 >> $OUT 2>&1 \
    || { log "$2: stage 1 FAILED"; return 1; }
  .venv/bin/python scripts/export_onejev_merged.py --run $2 >> $OUT 2>&1 || { log "$2: merge FAILED"; return 1; }
  log "$2: stage 1 done, merged"
}

stage2() {  # start model dir, run name, seed
  [ -f runs/$2/val_metrics.jsonl ] && { log "$2: stage 2 exists, skipped"; return 0; }
  [ -d runs/$2 ] && { mkdir -p runs/_aborted; mv runs/$2 runs/_aborted/$2.$(date +%Y%m%d-%H%M); }
  log "$2: stage 2 start (GPU $GPU)"
  .venv/bin/python scripts/train_onejev.py --data $DTA --val-every 100000 --no-eval-at-start -- \
    --model $1 --train data/processed/onejev/$DTA/train.jsonl \
    --name $2 --runs-dir runs --device cuda:0 --lr 1e-4 --epochs 1 --max-len 8192 --batch-tokens 16384 \
    --max-rows 64 --accum-rows 64 --lora-r 16 --lora-alpha 16 --lora-dropout 0 --weight-decay 0.01 --warmup-frac 0.1 \
    --seed $3 --log-every 10 --lora-autocast --no-gradient-checkpointing --save-every 100000 >> $OUT 2>&1 \
    && log "$2: stage 2 done" || { log "$2: stage 2 FAILED"; return 1; }
}

job() {  # e.g. A1, B2, C3, D1
  local S=${1:0:1} K=${1:1:1}
  OUT=runs/data-ablation.$1.out
  case $S in
    A) stage2 $M OneJev-0.8B-base__clefdta2018train__lr1e-4-ep1__seed$K $K ;;
    B) R1=OneJev-0.8B__cochrane-only_neg1__slot-causal__lora16__seed$K
       stage1 ${B}__cochrane-only $R1 $K 0.0346 && \
       stage2 runs/$R1/merged/adapter OneJev-0.8B-cochraneonly-slot__clefdta2018train__lr1e-4-ep1__seed$K $K ;;
    C) R1=OneJev-0.8B__plus-cochrane-train_neg1__slot-causal__lora16__seed$K
       stage1 $B $R1 $K 0.0285 && \
       stage2 runs/$R1/merged/adapter OneJev-0.8B-cochrane-slot__clefdta2018train__lr1e-4-ep1__seed$K $K ;;
    D) R1=OneJev-0.8B__synergy-only_neg1__slot-causal__lora16__seed$K
       stage1 ${B}__synergy-only $R1 $K 0.1575 && \
       stage2 runs/$R1/merged/adapter OneJev-0.8B-synergyonly-slot__clefdta2018train__lr1e-4-ep1__seed$K $K ;;
  esac
}

if [ "${1:-}" = lane ]; then
  GPU=$2
  export CUDA_DEVICE_ORDER=PCI_BUS_ID CUDA_VISIBLE_DEVICES=$GPU PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True
  if [ "${3:-}" = wait4b ]; then
    log "lane $GPU: waiting for the 4B KD student"
    while pgrep -f "kd-9bdta-resume.sh 4B" > /dev/null; do sleep 60; done
  fi
  log "lane $GPU: start"
  while true; do
    J=$(flock $JOBS.lock bash -c "J=\$(head -1 $JOBS); [ -n \"\$J\" ] && { sed -i 1d $JOBS; echo \$J >> $TAKEN; echo \$J; }")
    [ -z "$J" ] && break
    job $J || log "job $J FAILED (lane $GPU continues)"
  done
  log "lane $GPU: no jobs left"
fi
