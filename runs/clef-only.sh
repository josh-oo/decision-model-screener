#!/bin/bash
# Ablation (user, 2026-11-28): is training on CLEF TAR data alone as good as the 2-stage recipe (Cochrane -> DTA)
# at the same number of steps? Val only (17 reviews), no test scoring.
#   A = OneJev-0.8B base -> DTA 1:1 rows (data/release/rows/dta, 14,238 rows, 71 topics), 2,600 steps (~12.8 epochs;
#       2-stage seeds 1-3 take 2,395+203 / 2,394+205 / 2,398+205 steps), lr 1e-4, warmup 3% (stage-1 recipe, the
#       long run), cosine to 0, last checkpoint; val every 203 steps (~1 epoch) to see over-fitting, not to select.
#   B = runs/final/0.8B_cochrane_lr0.0001_dta_seed{s} (existing).
#   C = base -> DTA 1:1, 1 epoch (stage-2 recipe, warmup 10%): the same rows without matched steps (entry 38 at 1:1,
#       final data), ~20 min per seed.
# Waits until each GPU has had no compute process for 3 minutes (other sessions' jobs are never touched).
#   lane 0 (GPU 0): pilot, A seed 1, A seed 3      lane 1 (GPU 1): A seed 2, C seeds 1-3
#   setsid nohup bash runs/clef-only.sh > runs/clef-only.nohup 2>&1 &      log: runs/clef-only.log
set -uo pipefail
cd "$(dirname "$0")/.."
ROOT=$PWD; LOG=runs/clef-only.log
log() { echo "$(date '+%F %T') $1" >> $LOG; }
export SCREENER_DATA=$ROOT/data/release SCREENER_RUNS=$ROOT/runs/final ONEJEV=$ROOT/external/OneJev HF_HUB_OFFLINE=1

wait_gpu() {  # gpu: free = no compute process for 6 checks in a row (30 s apart)
  local uuid free=0; uuid=$(nvidia-smi -i $1 --query-gpu=uuid --format=csv,noheader)
  while [ $free -lt 6 ]; do
    if nvidia-smi --query-compute-apps=gpu_uuid --format=csv,noheader | grep -q "$uuid"; then free=0; else free=$((free+1)); fi
    sleep 30
  done
}

run() {  # gpu name steps epochs warmup pilot
  (cd release/notebooks && CUDA_DEVICE_ORDER=PCI_BUS_ID CUDA_VISIBLE_DEVICES=$1 PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True \
    $ROOT/.venv/bin/python - "$2" "$3" "$4" "$5" "$6" > $ROOT/runs/clef-only.$2.out 2>&1 <<'PY'
import sys, re
sys.path.insert(0, "..")
from screener import model
name, steps, epochs, warmup, pilot = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), float(sys.argv[4]), sys.argv[5] == "True"
seed = int(re.search(r"seed(\d+)", name).group(1))
kw = dict(max_steps=5, val_limit=256) if pilot else dict(max_steps=steps, eval_every=203 if epochs > 1 else 100_000)
print(model.train(name, model.base_model("0.8B"), "dta", lr=1e-4, warmup_frac=warmup, seed=seed,
                  gradient_checkpointing=False, epochs=epochs, **kw))
PY
  ) && log "$2 done (GPU $1)" || { log "$2 FAILED (GPU $1)"; return 1; }
}
A() { log "A seed $2 start (GPU $1)"; run $1 0.8B_base_dta_2600steps_seed$2 2600 13 0.03 False; }
C() { log "C seed $2 start (GPU $1)"; run $1 0.8B_base_dta_seed$2 0 1 0.1 False; }

lane0() {
  wait_gpu 0; log "GPU 0 free"
  run 0 0.8B_base_dta_2600steps_seed1_pilot 5 13 0.03 True && touch runs/clef-only.pilot_ok || { touch runs/clef-only.pilot_failed; return 1; }
  A 0 1; A 0 3
}
lane1() {
  wait_gpu 1; log "GPU 1 free"
  while [ ! -e runs/clef-only.pilot_ok ]; do [ -e runs/clef-only.pilot_failed ] && return 1; sleep 30; done
  A 1 2; for s in 1 2 3; do C 1 $s; done
}
rm -f runs/clef-only.pilot_ok runs/clef-only.pilot_failed
log "queued: waiting for free GPUs"
lane0 & P0=$!; lane1 & P1=$!; wait $P0 $P1
{
  echo "== A = CLEF only, 2,600 steps (base -> DTA 1:1) vs B = Cochrane -> DTA 1:1 (final 0.8B)"
  .venv/bin/python scripts/compare_run_sets.py --a 'final/0.8B_base_dta_2600steps_seed{s}' --b 'final/0.8B_cochrane_lr0.0001_dta_seed{s}'
  echo; echo "== C = CLEF only, 1 epoch vs B"
  .venv/bin/python scripts/compare_run_sets.py --a 'final/0.8B_base_dta_seed{s}' --b 'final/0.8B_cochrane_lr0.0001_dta_seed{s}'
  echo; echo "== A vs C (more steps on the same rows)"
  .venv/bin/python scripts/compare_run_sets.py --a 'final/0.8B_base_dta_2600steps_seed{s}' --b 'final/0.8B_base_dta_seed{s}'
} > runs/clef-only.compare.txt 2>&1 && log "comparison written: runs/clef-only.compare.txt" || log "comparison FAILED"
log "all done"
