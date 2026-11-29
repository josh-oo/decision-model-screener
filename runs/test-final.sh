#!/bin/bash
# Test scoring of the frozen final models with vLLM (user, 2026-11-28): all 31 CLEF TAR 2019 Task 2 test reviews, i.e.
# the 20 Intervention reviews (benchmark/test, main results) and the other 11 (benchmark/test_other: DTA 8,
# qualitative 2, prognosis 1), plus val with the same engine (val and test from one scorer; agreement with the
# training-time PyTorch val scores is checked by scripts/vllm_agree.py). Once per frozen model; a split with scores is
# never scored again.
# Models = final recipe (stage-1 lr 1e-4, stage 2 on 71 DTA topics 1:1), LAST checkpoint of each stage:
#   0.8B seeds 1-3, 4B seed 1, 9B seed 1 (runs/final/<size>_cochrane_lr0.0001_dta_seed<s>).
# Scorer: scripts/score_vllm.py (vLLM 0.34 pooling runner, fp32 readout of the two letters, prefix cache, timed per
# review with the cache reset before each review; paper reports the mean over reviews, decision 2026-11-28).
# One model alone per GPU, so the timings are clean. Starts when the 0.8B checkpoint study is done (both GPUs busy until
# then) and the 9B is trained. GPU 0: 9B; GPU 1: 4B, then 0.8B seeds 1-3.
# Output: runs/final/<run>/vllm/{val,test,test_other}_scores.jsonl, speed_reviews.jsonl, speed.jsonl
#   setsid nohup bash runs/test-final.sh > runs/test-final.nohup 2>&1 &      log: runs/final-retrain.log
set -uo pipefail
cd "$(dirname "$0")/.."
ROOT=$PWD; LOG=runs/final-retrain.log
log() { echo "$(date '+%F %T') $1" >> $LOG; }
export SCREENER_DATA=$ROOT/data/release SCREENER_RUNS=$ROOT/runs/final ONEJEV=$ROOT/external/OneJev
export CUDA_DEVICE_ORDER=PCI_BUS_ID
mkdir -p runs/final/notebooks

merge() { .venv/bin/python - "$1" <<'EOF'
import json, sys
sys.path.insert(0, "release")
from screener import RUNS, model
run = sys.argv[1]
print(model.merge(run, json.loads((RUNS / run / "args.json").read_text())["model"]))
EOF
}
score() { local gpu=$1 run=$2
  { merge $run && CUDA_VISIBLE_DEVICES=$gpu ~/.venvs/vllm/bin/python scripts/score_vllm.py $run; } \
    >> runs/final/notebooks/test_$run.log 2>&1 \
    && log "test scoring (vLLM): $run done" || log "test scoring (vLLM): $run FAILED (runs/final/notebooks/test_$run.log)"
}
log "test scoring (vLLM) queued (waits for the ckpt study and the 9B)"
until grep -qE "ckpt-study (done|analysis FAILED)" $LOG && grep -qE "9B_lr1e-4_seed1 (done|FAILED)" $LOG; do sleep 120; done
log "test scoring (vLLM) start: val + 31 test reviews, last-checkpoint final models"
score 0 9B_cochrane_lr0.0001_dta_seed1 &
{ score 1 4B_cochrane_lr0.0001_dta_seed1
  for s in 1 2 3; do score 1 0.8B_cochrane_lr0.0001_dta_seed$s; done; } &
wait
log "test scoring (vLLM) done"
