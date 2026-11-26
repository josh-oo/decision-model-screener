#!/bin/bash
# Stage-2 ratio 1:1 vs 1:3 on the DTA part of the official CLEF TAR 2019 development set (71 topics, tables removed
# from the criteria, strict leakage guard; development, 2026-11-26, user). Rows: scripts/build_dta71.py (PubMed fetch
# throttled to 1.5 MB/s). One factor: the ratio (1:1 rows are a subset of the 1:3 rows); the step count follows from
# it (~205 vs ~410 steps). Start: the release stage-1 models runs/0.8B_cochrane_seed{1,2,3} (trained on the old
# stage-1 rows; val not affected). Release code, lr 1e-4, warmup 10%, 1 epoch, seeds 1-3, last checkpoint.
#   lane 0 (GPU 0): 1:1 pilot + seeds 1-3      lane 1 (GPU 1): 1:3 pilot + seeds 1-3
# Then: 1:1 vs 1:3, each vs the release 1:3 on 36 topics (several factors), calibration raw and prior-corrected.
#   setsid nohup bash runs/dta71-ratio.sh > runs/dta71-ratio.nohup 2>&1 &      log: runs/dta71-ratio.log
set -euo pipefail
cd "$(dirname "$0")/.."
ROOT=$PWD
LOG=runs/dta71-ratio.log
log() { echo "$(date '+%F %T') $1" >> $LOG; }

if [ ! -f data/dev/dta71/build.json ]; then
  log "build rows (PubMed fetch <= 1.5 MB/s)"
  SCREENER_DATA=$ROOT/data/release .venv/bin/python scripts/build_dta71.py > runs/dta71-ratio.build.out 2>&1 \
    && log "rows built: $(tail -1 runs/dta71-ratio.build.out)" || { log "build FAILED"; exit 1; }
fi
export SCREENER_RUNS=$ROOT/runs/dev SCREENER_DATA=$ROOT/data/dev/dta71 ONEJEV=$ROOT/external/OneJev

run() {  # gpu ratio seed pilot
  (cd release/notebooks && CUDA_DEVICE_ORDER=PCI_BUS_ID CUDA_VISIBLE_DEVICES=$1 PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True \
    $ROOT/.venv/bin/python - "$2" "$3" "$4" "$ROOT" <<'PY'
import sys
sys.path.insert(0, "..")
from screener import model
ratio, seed, pilot, root = sys.argv[1], int(sys.argv[2]), sys.argv[3] == "True", sys.argv[4]
recipe = dict(seed=seed, gradient_checkpointing=False) | (dict(max_steps=5, val_limit=256) if pilot else {})
name = f"0.8B_cochrane_dta71_{ratio}_seed{seed}" + ("_pilot" if pilot else "")
start = f"{root}/runs/0.8B_cochrane_seed{seed}/merged/adapter"
print(model.train(name, start, f"dta71_{ratio}", lr=1e-4, warmup_frac=0.1, **recipe))
PY
  )
}
lane() {  # gpu ratio
  log "lane $2 (GPU $1): pilot start"
  run $1 $2 1 True > runs/dta71-ratio.$2.pilot.out 2>&1 && log "lane $2: pilot done" || { log "lane $2: pilot FAILED"; return 1; }
  for s in 1 2 3; do
    log "lane $2: seed $s start"
    run $1 $2 $s False > runs/dta71-ratio.$2.seed$s.out 2>&1 && log "lane $2: seed $s done" || { log "lane $2: seed $s FAILED"; return 1; }
  done
}
lane 0 1to1 & P0=$!
lane 1 1to3 & P1=$!
ok=1; wait $P0 || ok=0; wait $P1 || ok=0
[ $ok = 1 ] || { log "a lane FAILED, no comparison"; exit 1; }

{
  echo "== A = 1:1, B = 1:3 (71 topics)"
  .venv/bin/python scripts/compare_run_sets.py --a 'dev/0.8B_cochrane_dta71_1to1_seed{s}' --b 'dev/0.8B_cochrane_dta71_1to3_seed{s}'
  for r in 1to1 1to3; do
    echo; echo "== A = $r (71 topics), B = release 1:3 (36 topics; differs in topics, criteria tables, leakage guard, ratio rule)"
    .venv/bin/python scripts/compare_run_sets.py --a "dev/0.8B_cochrane_dta71_${r}_seed{s}" --b '0.8B_cochrane_dta_seed{s}'
  done
  echo; echo "== calibration, raw and prior-corrected to the natural include share of the 71 topics (abstract and content level)"
  .venv/bin/python - <<'PY'
import json, numpy as np, pandas as pd
from pathlib import Path
b = json.load(open("data/dev/dta71/build.json"))
inc = sum(1 for l in open("data/dev/dta71/rows/dta71_1to1/train.jsonl") if json.loads(l)["target"]["yes"] == 1)
# natural share: includes / all candidates of the 71 topics, from the same qrels the build read
import sys; sys.path.insert(0, "release")
import os
from screener import data
t2 = Path("data/release/raw/clef_tar/2018-TAR/Task2")
q = {**data.qrels(t2 / "Training/qrels/full.train.abs.2018.qrels"), **data.qrels(t2 / "Testing/qrels/full.test.abs.2018.qrels")}
q = {k: v for k, v in q.items() if k[0] in set(b["topics"])}
pi_t = sum(q.values()) / len(q)
lg = lambda p: np.log(np.clip(p, 1e-12, 1 - 1e-12) / (1 - np.clip(p, 1e-12, 1 - 1e-12)))
args = []
for r, pi in (("1to1", 0.5), ("1to3", 0.25)):
    for s in (1, 2, 3):
        f = sorted(Path(f"runs/dev/0.8B_cochrane_dta71_{r}_seed{s}/val_scores").glob("step-*.jsonl"))[-1]
        df = pd.read_json(f, lines=True); args.append(f"{r}_s{s}_raw={f}")
        df["p"] = 1 / (1 + np.exp(-(lg(df.p.to_numpy(float)) - lg(pi) + lg(pi_t))))
        out = Path(f"runs/dev/priorshift/dta71_{r}_seed{s}/val_scores") / f.name
        out.parent.mkdir(parents=True, exist_ok=True); df.to_json(out, orient="records", lines=True)
        args.append(f"{r}_s{s}_corr={out}")
print(f"natural include share of the 71 topics: {pi_t:.4f}")
open("runs/dta71-ratio.calib-args", "w").write(" ".join(args))
PY
  .venv/bin/python scripts/calibration.py $(cat runs/dta71-ratio.calib-args)
} > runs/dta71-ratio.compare.txt 2>&1 && log "comparison written: runs/dta71-ratio.compare.txt" || log "comparison FAILED"
