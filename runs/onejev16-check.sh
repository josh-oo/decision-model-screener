#!/bin/bash
# Is OneJev 1.6 worth switching to? (development, 2026-11-25; user: check this before the 1:1 DTA ratio test.)
# One factor: the start weights, OmniJev/OneJev1.6-0.8B @ bcd88a38 instead of OmniJev/OneJev-0.8B @ c02e305. Same
# architecture, tokenizer, chat template and config (checked 2026-11-25: byte-identical config/template/tokenizer
# files, same 473 tensors with the same shapes and dtypes; the old file also stores the tied lm_head). Same release
# code, data (data/release/rows: cochrane, dta 1:3), hyperparameters and seeds as release/reproduce.sh
# 0.8B_cochrane{,_dta}_seed{1,2,3}, which are the comparison (paired, per review, mean over 3 seeds).
#   1. zero-shot: both untuned base models score the 17 val reviews (fp32 readout, same rows)
#   2. 5-step pilot on 256 val records
#   3. seeds 1-3: stage 1 Cochrane -> merge -> stage 2 DTA (~2.3 GPU-h per seed)
#   4. paired comparisons -> runs/onejev16-check.compare.txt
# Waits for the OneJev 1.6 0.8B download (runs/download-onejev16.sh) and lets runs/neg-ratio-check.sh take the first
# free GPU, then waits for a second free GPU. Outputs in runs/dev/ (no development runs among the release runs).
#   setsid nohup bash runs/onejev16-check.sh > runs/onejev16-check.nohup 2>&1 &      log: runs/onejev16-check.log
set -euo pipefail
cd "$(dirname "$0")/.."
ROOT=$PWD
export SCREENER_RUNS=$ROOT/runs/dev SCREENER_DATA=$ROOT/data/release ONEJEV=$ROOT/external/OneJev
LOG=runs/onejev16-check.log
log() { echo "$(date '+%F %T') $1" >> $LOG; }
OLD=$HOME/.cache/huggingface/hub/models--OmniJev--OneJev-0.8B/snapshots/c02e305b430b56c1e82f9675ba8c293a22646891
NEW=$HOME/.cache/huggingface/hub/models--OmniJev--OneJev1.6-0.8B/snapshots/bcd88a382f314b26cb7b1b7f369c1ed3502ee7a0

log "waiting for the OneJev1.6-0.8B download"
until grep -q "done: $NEW" runs/download-onejev16/log.txt 2>/dev/null; do sleep 60; done
log "download verified; waiting until runs/neg-ratio-check.sh has its GPU"
until grep -q "starting\|FAILED\|comparison" runs/neg-ratio-check.log; do sleep 120; done
sleep 300  # its training process must be on its GPU before we look for a free one
free_gpu() { for g in 0 1; do [ -z "$(nvidia-smi -i $g --query-compute-apps=pid --format=csv,noheader)" ] && { echo $g; return; }; done; }
while [ -z "$(free_gpu)" ]; do sleep 300; done
GPU=$(free_gpu)
log "GPU $GPU free, starting"

py() {  # python code on the chosen GPU, run from release/notebooks like the notebooks
  (cd release/notebooks && CUDA_DEVICE_ORDER=PCI_BUS_ID CUDA_VISIBLE_DEVICES=$GPU PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True \
    $ROOT/.venv/bin/python - "$@")
}

log "zero-shot start"
py "$OLD" "$NEW" >> runs/onejev16-check.zeroshot.out 2>&1 <<'PY' && log "zero-shot done" || { log "zero-shot FAILED"; exit 1; }
import sys
sys.path.insert(0, "..")
import pandas as pd
from screener import RUNS, DATA, model
from screener.data import read
from screener.metrics import summary
rows = read(DATA / "rows" / "benchmark" / "val.jsonl")
meta = pd.DataFrame(read(DATA / "rows" / "benchmark" / "val.meta.jsonl")).drop(columns="label_source")
for tag, path in [("onejev10", sys.argv[1]), ("onejev16", sys.argv[2])]:
    out = RUNS / f"0.8B_zeroshot_{tag}" / "val_scores" / "step-000000.jsonl"
    if not out.exists():
        bundle = model.load(path)
        s = meta.copy()
        s.insert(2, "p", model.score(bundle, rows))
        out.parent.mkdir(parents=True, exist_ok=True)
        s.to_json(out, orient="records", lines=True)
        del bundle
    print(tag, "\n", summary(pd.read_json(out, lines=True)), flush=True)
PY

train() {  # seed pilot(True/False)
  py "$1" "$2" "$NEW" <<'PY'
import sys
sys.path.insert(0, "..")
from screener import model
seed, pilot, base = int(sys.argv[1]), sys.argv[2] == "True", sys.argv[3]
recipe = dict(seed=seed, gradient_checkpointing=False) | (dict(max_steps=5, val_limit=256) if pilot else {})
suffix = f"_seed{seed}" + ("_pilot" if pilot else "")
s1 = f"0.8B-oj16_cochrane{suffix}"
print(model.train(s1, base, "cochrane", lr=2e-4, warmup_frac=0.0346, eval_every=441, **recipe), flush=True)
start = model.merge(s1, base)
print(model.train(f"0.8B-oj16_cochrane_dta{suffix}", str(start), "dta", lr=1e-4, warmup_frac=0.1, **recipe))
PY
}

log "pilot start"
train 1 True > runs/onejev16-check.pilot.out 2>&1 && log "pilot done" || { log "pilot FAILED"; exit 1; }
for s in 1 2 3; do
  log "seed $s start"
  train $s False > runs/onejev16-check.seed$s.out 2>&1 && log "seed $s done" || { log "seed $s FAILED"; exit 1; }
done
{
  echo "== stage 1 + DTA (final models): A = OneJev 1.6, B = OneJev 1.0 (release runs)"
  .venv/bin/python scripts/compare_run_sets.py --a 'dev/0.8B-oj16_cochrane_dta_seed{s}' --b '0.8B_cochrane_dta_seed{s}'
  echo; echo "== stage 1 only"
  .venv/bin/python scripts/compare_run_sets.py --a 'dev/0.8B-oj16_cochrane_seed{s}' --b '0.8B_cochrane_seed{s}'
  echo; echo "== zero-shot (untuned)"
  .venv/bin/python scripts/compare_run_sets.py --a 'dev/0.8B_zeroshot_onejev16' --b 'dev/0.8B_zeroshot_onejev10' --seeds 1
} > runs/onejev16-check.compare.txt 2>&1 && log "comparison written: runs/onejev16-check.compare.txt" || log "comparison FAILED"
