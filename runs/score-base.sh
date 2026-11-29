#!/bin/bash
# Untrained base models (OneJev 1.0, pinned revisions in release/screener/model.py) scored like the final models
# (user, 2026-11-28): val, test (20 Intervention) and test_other (11), vLLM with fp32 readout, timed per review.
# Published frozen models, so test is scored once. Export: the base loaded by the release loader (text model) and saved
# as model.merge does, without an adapter -> runs/final/base_<size>_seed0/merged/adapter (same weights, bf16).
# GPU 0: 9B; GPU 1: 4B, then 0.8B. Output: runs/final/base_<size>_seed0/vllm/
#   setsid nohup bash runs/score-base.sh > runs/score-base.nohup 2>&1 &      log: runs/final-retrain.log
set -uo pipefail
cd "$(dirname "$0")/.."
ROOT=$PWD; LOG=runs/final-retrain.log
log() { echo "$(date '+%F %T') $1" >> $LOG; }
export SCREENER_DATA=$ROOT/data/release SCREENER_RUNS=$ROOT/runs/final ONEJEV=$ROOT/external/OneJev
export CUDA_DEVICE_ORDER=PCI_BUS_ID HF_HUB_OFFLINE=1
mkdir -p runs/final/notebooks

export_base() { .venv/bin/python - "$1" <<'EOF'
import shutil, sys
from pathlib import Path
sys.path.insert(0, "release")
from screener import RUNS, model
size = sys.argv[1]
out = RUNS / f"base_{size}_seed0" / "merged" / "adapter"
if not (out / "config.json").exists():
    base = model.base_model(size)
    bundle = model.load(base, None, device="cpu")
    bundle.model.save_pretrained(str(out), safe_serialization=True)
    bundle.tokenizer.save_pretrained(str(out))
    if (Path(base) / "chat_template.jinja").exists():
        shutil.copy(Path(base) / "chat_template.jinja", out / "chat_template.jinja")
print(out)
EOF
}
score() { local gpu=$1 size=$2 run=base_${2}_seed0
  { export_base $size && CUDA_VISIBLE_DEVICES=$gpu ~/.venvs/vllm/bin/python scripts/score_vllm.py $run; } \
    >> runs/final/notebooks/test_$run.log 2>&1 \
    && log "base scoring (vLLM): $run done" || log "base scoring (vLLM): $run FAILED (runs/final/notebooks/test_$run.log)"
}
log "base scoring (vLLM) start: untrained 0.8B / 4B / 9B on val + 31 test reviews"
score 0 9B &
{ score 1 4B; score 1 0.8B; } &
wait
log "base scoring (vLLM) done"
