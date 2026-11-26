#!/bin/bash
# Stage 2 at the natural include share (development, 2026-11-25; user): every candidate of the 36 CLEF TAR 2018 DTA
# training topics (data/dev/natural/rows/dta_natural, 147,988 rows, 2,195 includes = 1.48%; runs/dta-natural-rows.sh)
# instead of 3 sampled excludes per include. Start: the release stage-1 models runs/0.8B_cochrane_seed{1,2,3}
# (OneJev-0.8B c02e305; user: stay on OneJev 1.0 whatever the 1.6 check shows). Same release code, lr 1e-4,
# warmup 10%, 1 epoch, seeds 1-3. Not one factor: 1 epoch over 148k rows is ~2,312 steps (1:3: ~121), and the rows
# follow the extended leakage guard (val, test, test_other), which removes 92 rows of the 1:3 set (35 includes;
# papers of the other 11 CLEF 2019 test reviews). Val scored at step 120 (about the step count of the 1:3 runs; note:
# still in warmup, lr not decayed) and at the last step. Adapters saved every 120 steps; step 120 scored afterwards
# from adapter-step120, unmerged as in training-time scoring.
# Takes a free GPU after runs/onejev16-check.sh has its own. Outputs runs/dev/0.8B_cochrane_dtanatural_seed{s}/.
#   setsid nohup bash runs/dta-natural.sh > runs/dta-natural.nohup 2>&1 &      log: runs/dta-natural.log
set -euo pipefail
cd "$(dirname "$0")/.."
ROOT=$PWD
export SCREENER_RUNS=$ROOT/runs/dev SCREENER_DATA=$ROOT/data/dev/natural ONEJEV=$ROOT/external/OneJev
LOG=runs/dta-natural.log
log() { echo "$(date '+%F %T') $1" >> $LOG; }
[ -e data/dev/natural/rows/benchmark ] || ln -s $ROOT/data/release/rows/benchmark data/dev/natural/rows/benchmark

log "waiting until runs/onejev16-check.sh has its GPU"
until grep -q "starting\|FAILED" runs/onejev16-check.log; do sleep 120; done
sleep 300
free_gpu() { for g in 0 1; do [ -z "$(nvidia-smi -i $g --query-compute-apps=pid --format=csv,noheader)" ] && { echo $g; return; }; done; }
while [ -z "$(free_gpu)" ]; do sleep 300; done
GPU=$(free_gpu)
log "GPU $GPU free, starting"

run() {  # seed pilot(True/False)
  (cd release/notebooks && CUDA_DEVICE_ORDER=PCI_BUS_ID CUDA_VISIBLE_DEVICES=$GPU PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True \
    $ROOT/.venv/bin/python - "$1" "$2" "$ROOT" <<'PY'
import sys
sys.path.insert(0, "..")
import pandas as pd
from screener import RUNS, DATA, model
from screener.data import read
from screener.metrics import summary
seed, pilot, root = int(sys.argv[1]), sys.argv[2] == "True", sys.argv[3]
mid = 2 if pilot else 120
recipe = dict(seed=seed, gradient_checkpointing=False, save_every=mid) | (dict(max_steps=5, val_limit=256) if pilot else {})
name = f"0.8B_cochrane_dtanatural_seed{seed}" + ("_pilot" if pilot else "")
start = f"{root}/runs/0.8B_cochrane_seed{seed}/merged/adapter"
print("final:", model.train(name, start, "dta_natural", lr=1e-4, warmup_frac=0.1, **recipe), flush=True)
out = RUNS / name / "val_scores" / f"step-{mid:06d}.jsonl"
if not out.exists():
    rows = read(DATA / "rows" / "benchmark" / "val.jsonl")
    meta = pd.DataFrame(read(DATA / "rows" / "benchmark" / "val.meta.jsonl")).drop(columns="label_source")
    if pilot:
        rows, meta = rows[:256], meta[:256]
    bundle = model.load(start, RUNS / name / f"adapter-step{mid}", merge=False)
    meta.insert(2, "p", model.score(bundle, rows))
    meta.to_json(out, orient="records", lines=True)
    print(f"step {mid}:", summary(meta).to_dict(), flush=True)
PY
  )
}

log "pilot start"
run 1 True > runs/dta-natural.pilot.out 2>&1 && log "pilot done" || { log "pilot FAILED"; exit 1; }
for s in 1 2 3; do
  log "seed $s start"
  run $s False > runs/dta-natural.seed$s.out 2>&1 && log "seed $s done" || { log "seed $s FAILED"; exit 1; }
done
{
  for step in last 120; do
    echo "== natural (step $step) vs 1:3 release (last step)"
    .venv/bin/python scripts/compare_run_sets.py --a "dev/0.8B_cochrane_dtanatural_seed{s}" --b '0.8B_cochrane_dta_seed{s}' --step $step:last
    echo
  done
  echo "== natural (last) vs 1:1 (last)"
  .venv/bin/python scripts/compare_run_sets.py --a 'dev/0.8B_cochrane_dtanatural_seed{s}' --b 'dev/0.8B_cochrane_dta1to1_seed{s}'
  echo; echo "== calibration, abstract and content level"
  .venv/bin/python scripts/calibration.py $(for s in 1 2 3; do for f in runs/dev/0.8B_cochrane_dtanatural_seed$s/val_scores/step-*.jsonl; do
    echo "nat_s${s}_$(basename $f .jsonl)=$f"; done; done)
} > runs/dta-natural.compare.txt 2>&1 && log "comparison written: runs/dta-natural.compare.txt" || log "comparison FAILED"
