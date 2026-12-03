#!/bin/bash
# Stage 1 on criterion questions only (user, 2026-12-02). One factor against the final 0.8B recipe
# (runs/final/0.8B_cochrane_lr0.0001_dta_cont_seed{1,2,3}): the Stage 1 rows are question rows for the included
# Cochrane records (scripts/build_critq_train.py -> data/release_critq; include questions yes, contrast exclusions
# no). Same model, lr 1e-4, warmup 3%, 1 epoch, last step, seeds 1-3; Stage 2 unchanged (DTA, continued adapter).
# Not the same: no intermediate val evals during Stage 1 (eval_every 100000; ~3x the steps), the final val eval runs.
# Evaluation of the Stage 1 and the Stage 2 model, each once (frozen configurations, test included per user):
#   normal  : scripts/score_vllm.py, splits val test test_other (criteria as state, record as question)
#   question: scripts/critq_score.py with the cleaned GEPA questions, without and with contrast exclusions
#             (results/critq/questions_gepa_cleaned[_contrast][_test|_test_other].json), rule B in critq_compare.py
# Runs: runs/critq_train/ (run names as in runs/final). GPU 0 only (user), seeds one after the other. First a 5-step
# pilot.
#   setsid nohup bash runs/critq-train.sh > runs/critq_train/nohup 2>&1 &      log: runs/critq_train/critq-train.log
set -uo pipefail
cd "$(dirname "$0")/.."
ROOT=$PWD
mkdir -p runs/critq_train; LOG=runs/critq_train/critq-train.log
log() { echo "$(date -u '+%F %T') UTC $1" >> $LOG; }
export SCREENER_DATA=$ROOT/data/release_critq SCREENER_RUNS=$ROOT/runs/critq_train ONEJEV=$ROOT/external/OneJev HF_HUB_OFFLINE=1
export CUDA_DEVICE_ORDER=PCI_BUS_ID PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True
VLLM=~/.venvs/vllm/bin/python

stage1() { # $1 gpu, $2 seed, $3 "pilot" or ""
  CUDA_VISIBLE_DEVICES=$1 .venv/bin/python - "$2" "$3" <<'EOF'
import sys
sys.path.insert(0, "release")
from screener import model
seed, extra = int(sys.argv[1]), sys.argv[2]
kw = dict(max_steps=5, val_limit=256) if extra == "pilot" else {}
name = f"0.8B_cochrane_lr0.0001_seed{seed}" + ("_pilot" if extra == "pilot" else "")
print(model.train(name, model.base_model("0.8B"), "cochrane", lr=1e-4, warmup_frac=0.03, save_every=100_000,
                  eval_every=100_000, seed=seed, gradient_checkpointing=False, **kw))
if extra != "pilot":
    print(model.merge(name, model.base_model("0.8B")))
EOF
}

evaluate() { # $1 gpu, $2 run
  CUDA_VISIBLE_DEVICES=$1 $VLLM scripts/score_vllm.py $2 --splits val test test_other || return 1
  for split in val test test_other; do
    sfx=$([ $split = val ] && echo "" || echo "_$split")
    for q in gepa_cleaned gepa_cleaned_contrast; do
      CUDA_VISIBLE_DEVICES=$1 $VLLM scripts/critq_score.py results/critq/questions_${q}${sfx}.json --run $2 \
        --split $split --cache-name critq_train__$2 || return 1
    done
  done
}

lane() { # $1 gpu
  for s in 1 2 3; do
    mkdir runs/critq_train/claim_seed$s 2>/dev/null || continue   # atomic: one GPU per seed
    s1=0.8B_cochrane_lr0.0001_seed$s; s2=0.8B_cochrane_lr0.0001_dta_cont_seed$s
    log "GPU $1 seed $s stage 1"
    stage1 $1 $s "" > runs/critq_train/stage1_seed$s.log 2>&1 || { log "seed $s stage 1 FAILED"; continue; }
    log "GPU $1 seed $s eval stage 1"
    evaluate $1 $s1 > runs/critq_train/eval_$s1.log 2>&1 || log "seed $s eval stage 1 FAILED"
    log "GPU $1 seed $s stage 2"
    CUDA_VISIBLE_DEVICES=$1 .venv/bin/python scripts/stage2_continued.py --size 0.8B --seed $s > runs/critq_train/stage2_seed$s.log 2>&1 \
      || { log "seed $s stage 2 FAILED"; continue; }
    log "GPU $1 seed $s eval stage 2"
    evaluate $1 $s2 > runs/critq_train/eval_$s2.log 2>&1 && log "seed $s done" || log "seed $s eval stage 2 FAILED"
  done
}

gpu_free() { [ -z "$(nvidia-smi -i $1 --query-compute-apps=pid --format=csv,noheader)" ]; }
until gpu_free 0; do sleep 60; done
log "pilot (5 steps, 256 val records, GPU 0)"
stage1 0 1 pilot > runs/critq_train/pilot.log 2>&1 || { log "pilot FAILED, see runs/critq_train/pilot.log"; exit 1; }
log "pilot done: $(grep -o '"examples_per_s": [0-9.]*' runs/critq_train/0.8B_cochrane_lr0.0001_seed1_pilot/log.jsonl | tail -1)"

lane 0   # GPU 0 only (user, 2026-12-02): seeds 1-3 one after the other
log "all done"
