#!/bin/bash
# One seed of the title ablation (same steps and settings as runs/title-ablation.sh), so that seeds can run on both GPUs
# (user, 2026-12-01: seed 3 moved to the idle GPU 0; the runs/title-ablation.sh loop was stopped during seed 2 stage 1,
# its stage-1 process left running, and seed 2 finished with this script, WAIT_PID = that process, SKIP_STAGE1=1).
#   SEED=3 GPU=0 setsid nohup bash runs/title-seed.sh > runs/title/logs/seed3.nohup 2>&1 &
#   SEED=2 GPU=1 SKIP_STAGE1=1 WAIT_PID=<pid> setsid nohup bash runs/title-seed.sh > runs/title/logs/seed2.nohup 2>&1 &
set -uo pipefail
cd "$(dirname "$0")/.."
ROOT=$PWD; s=$SEED; LOG=runs/title/logs/title-ablation.log
log() { echo "$(date -u '+%F %T') UTC $1 (GPU $GPU, runs/title-seed.sh)" >> $LOG; }
export SCREENER_DATA=$ROOT/data/release_title SCREENER_RUNS=$ROOT/runs/title ONEJEV=$ROOT/external/OneJev HF_HUB_OFFLINE=1
export CUDA_DEVICE_ORDER=PCI_BUS_ID PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True CUDA_VISIBLE_DEVICES=$GPU
if [ -n "${WAIT_PID:-}" ]; then while kill -0 $WAIT_PID 2>/dev/null; do sleep 30; done; fi
until [ -z "$(nvidia-smi -i $GPU --query-compute-apps=pid --format=csv,noheader)" ]; do sleep 60; done
if [ -z "${SKIP_STAGE1:-}" ]; then
  log "seed $s stage 1"
  .venv/bin/python - "$s" > runs/title/logs/stage1_seed$s.log 2>&1 <<'PY' || { log "seed $s stage 1 FAILED"; exit 1; }
import sys
sys.path.insert(0, "release")
from screener import model
seed = int(sys.argv[1])
print(model.train(f"0.8B_cochrane_lr0.0001_seed{seed}", model.base_model("0.8B"), "cochrane", lr=1e-4, warmup_frac=0.03,
                  save_every=100_000, eval_every=441, seed=seed, gradient_checkpointing=False))
PY
fi
[ -f runs/title/0.8B_cochrane_lr0.0001_seed$s/adapter/adapter_config.json ] || { log "seed $s stage-1 adapter missing"; exit 1; }
log "seed $s stage 2"
.venv/bin/python scripts/stage2_continued.py --size 0.8B --seed $s > runs/title/logs/stage2_seed$s.log 2>&1 \
  || { log "seed $s stage 2 FAILED"; exit 1; }
log "seed $s vLLM val"
~/.venvs/vllm/bin/python scripts/score_vllm.py 0.8B_cochrane_lr0.0001_dta_cont_seed$s --splits val >> runs/title/logs/stage2_seed$s.log 2>&1 \
  && log "seed $s done" || log "seed $s vLLM val FAILED"
