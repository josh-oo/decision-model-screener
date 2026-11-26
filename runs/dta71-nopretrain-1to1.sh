#!/bin/bash
# As runs/dta71-nopretrain.sh, but on the 1:1 rows (final stage-2 ratio, user 2026-11-26): A = OneJev-0.8B base ->
# dta71_1to1, B = runs/dev/0.8B_cochrane_dta71_1to1_seed{s}. Seeds 1-3, lr 1e-4, warmup 10%, 1 epoch (~205 steps).
#   GPU 1: seeds 1, 2 now; GPU 0: seed 3 after runs/dta71-nopretrain.sh has finished seed 3.
#   setsid nohup bash runs/dta71-nopretrain-1to1.sh > runs/dta71-nopretrain-1to1.nohup 2>&1 &
set -euo pipefail
cd "$(dirname "$0")/.."
ROOT=$PWD
LOG=runs/dta71-nopretrain-1to1.log
log() { echo "$(date '+%F %T') $1" >> $LOG; }
export SCREENER_RUNS=$ROOT/runs/dev SCREENER_DATA=$ROOT/data/dev/dta71 ONEJEV=$ROOT/external/OneJev HF_HUB_OFFLINE=1
run() {  # gpu seed
  (cd release/notebooks && CUDA_DEVICE_ORDER=PCI_BUS_ID CUDA_VISIBLE_DEVICES=$1 PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True \
    $ROOT/.venv/bin/python - "$2" <<'PY'
import sys
sys.path.insert(0, "..")
from screener import model
seed = int(sys.argv[1])
print(model.train(f"0.8B_base_dta71_1to1_seed{seed}", model.base_model("0.8B"), "dta71_1to1", lr=1e-4, warmup_frac=0.1,
                  seed=seed, gradient_checkpointing=False))
PY
  )
}
one() {  # gpu seed
  log "seed $2 (GPU $1) start"
  run $1 $2 > runs/dta71-nopretrain-1to1.seed$2.out 2>&1 && log "seed $2 done" || { log "seed $2 FAILED"; return 1; }
}
( one 1 1 && one 1 2 ) & P1=$!
( until grep -qE "seed 3 (done|FAILED)" runs/dta71-nopretrain.log 2>/dev/null; do sleep 30; done; one 0 3 ) & P0=$!
ok=1; wait $P0 || ok=0; wait $P1 || ok=0
[ $ok = 1 ] || { log "a run FAILED, no comparison"; exit 1; }
{
  echo "== A = no pretraining (OneJev-0.8B base -> DTA 71 1:1), B = Cochrane -> DTA 71 1:1"
  .venv/bin/python scripts/compare_run_sets.py --a 'dev/0.8B_base_dta71_1to1_seed{s}' --b 'dev/0.8B_cochrane_dta71_1to1_seed{s}'
} > runs/dta71-nopretrain-1to1.compare.txt 2>&1 && log "comparison written" || log "comparison FAILED"
