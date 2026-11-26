#!/bin/bash
# Does Cochrane pretraining (stage 1) still add value now that stage 2 has 3x the data? (user, 2026-11-26)
# One factor: the start model. A = OneJev-0.8B base (pinned revision, model.BASE_MODELS) -> dta71_1to3;
# B = runs/dev/0.8B_cochrane_dta71_1to3_seed{s} (start: release stage-1 runs/0.8B_cochrane_seed{s}, runs/dta71-ratio.sh).
# Same rows, recipe (lr 1e-4, warmup 10%, 1 epoch, ~408 steps), seeds 1-3, last checkpoint. Earlier on the 36 old topics:
# FINDINGS entry 29, setting A (DTA only 41.7 vs 59.7 MAP abs).
#   lane 0 (GPU 0): pilot + seeds 1, 3      lane 1 (GPU 1): seed 2
#   setsid nohup bash runs/dta71-nopretrain.sh > runs/dta71-nopretrain.nohup 2>&1 &   log: runs/dta71-nopretrain.log
set -euo pipefail
cd "$(dirname "$0")/.."
ROOT=$PWD
LOG=runs/dta71-nopretrain.log
log() { echo "$(date '+%F %T') $1" >> $LOG; }
export SCREENER_RUNS=$ROOT/runs/dev SCREENER_DATA=$ROOT/data/dev/dta71 ONEJEV=$ROOT/external/OneJev HF_HUB_OFFLINE=1

run() {  # gpu seed pilot
  (cd release/notebooks && CUDA_DEVICE_ORDER=PCI_BUS_ID CUDA_VISIBLE_DEVICES=$1 PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True \
    $ROOT/.venv/bin/python - "$2" "$3" <<'PY'
import sys
sys.path.insert(0, "..")
from screener import model
seed, pilot = int(sys.argv[1]), sys.argv[2] == "True"
recipe = dict(seed=seed, gradient_checkpointing=False) | (dict(max_steps=5, val_limit=256) if pilot else {})
name = f"0.8B_base_dta71_1to3_seed{seed}" + ("_pilot" if pilot else "")
print(model.train(name, model.base_model("0.8B"), "dta71_1to3", lr=1e-4, warmup_frac=0.1, **recipe))
PY
  )
}
one() {  # gpu seed
  log "seed $2 (GPU $1) start"
  run $1 $2 False > runs/dta71-nopretrain.seed$2.out 2>&1 && log "seed $2 done" || { log "seed $2 FAILED"; return 1; }
}
log "pilot start"
run 0 1 True > runs/dta71-nopretrain.pilot.out 2>&1 && log "pilot done" || { log "pilot FAILED"; exit 1; }
( one 0 1 && one 0 3 ) & P0=$!
one 1 2 & P1=$!
ok=1; wait $P0 || ok=0; wait $P1 || ok=0
[ $ok = 1 ] || { log "a run FAILED, no comparison"; exit 1; }
{
  echo "== A = no pretraining (OneJev-0.8B base -> DTA 71 1:3), B = Cochrane -> DTA 71 1:3"
  .venv/bin/python scripts/compare_run_sets.py --a 'dev/0.8B_base_dta71_1to3_seed{s}' --b 'dev/0.8B_cochrane_dta71_1to3_seed{s}'
} > runs/dta71-nopretrain.compare.txt 2>&1 && log "comparison written" || log "comparison FAILED"
