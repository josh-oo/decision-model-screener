#!/bin/bash
# Title ablation at 9B (user, 2026-12-02), as runs/title-4b.sh + runs/title-4b-inputs.sh: review title + criteria
# (data/release_title), otherwise the 9B recipe of runs/final/9B_cochrane_lr0.0001_{seed1,dta_cont_seed1} (stage 1
# Cochrane lr 1e-4, warmup 3%, eval every 441, gradient checkpointing; stage 2 DTA continued adapter, lr 1e-4, warmup
# 10%). Seed 1 only (as the existing 9B). Intermediate checkpoints not saved (save_every 100000, as the title 0.8B/4B;
# the last checkpoint is reported either way). Val only (test untouched); then the inference-input check (_notitle,
# _titleonly) as for 0.8B/4B.
# Starts on whichever GPU is free first (user: "as soon as the first gpu is free"); 5-step pilot first.
# About 28 h (untitled 9B: stage 1 24.9 h, stage 2 ~2.6 h).
#   WAIT0=<pid> WAIT1=<pid> setsid nohup bash runs/title-9b.sh > runs/title/logs/9b.nohup 2>&1 &   log: runs/title/logs/title-ablation.log
set -uo pipefail
cd "$(dirname "$0")/.."
ROOT=$PWD; s=1; LOG=runs/title/logs/title-ablation.log; RUN=9B_cochrane_lr0.0001_dta_cont_seed$s
# A GPU counts as free when nothing runs on it, the job chain that used it at launch has exited (WAIT0/WAIT1 = pid of
# that chain's shell; the GPU-1 critq chain has gaps between its jobs), and it is still empty 2 min later.
free() { local w=WAIT$1; [ -n "${!w:-}" ] && kill -0 ${!w} 2>/dev/null && return 1
  [ -z "$(nvidia-smi -i $1 --query-compute-apps=pid --format=csv,noheader)" ] || return 1; sleep 120
  [ -z "$(nvidia-smi -i $1 --query-compute-apps=pid --format=csv,noheader)" ]; }
GPU=""
until [ -n "$GPU" ]; do for g in 0 1; do free $g && { GPU=$g; break; }; done; [ -n "$GPU" ] || sleep 60; done
log() { echo "$(date -u '+%F %T') UTC 9B $1 (GPU $GPU, runs/title-9b.sh)" >> $LOG; }
export SCREENER_DATA=$ROOT/data/release_title SCREENER_RUNS=$ROOT/runs/title ONEJEV=$ROOT/external/OneJev HF_HUB_OFFLINE=1
export CUDA_DEVICE_ORDER=PCI_BUS_ID PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True CUDA_VISIBLE_DEVICES=$GPU
stage1() { # $1 = "pilot" or ""
  .venv/bin/python - "$s" "$1" <<'PY'
import sys
sys.path.insert(0, "release")
from screener import model
seed, extra = int(sys.argv[1]), sys.argv[2]
kw = dict(max_steps=5, val_limit=256) if extra == "pilot" else {}
name = f"9B_cochrane_lr0.0001_seed{seed}" + ("_pilot" if extra == "pilot" else "")
print(model.train(name, model.base_model("9B"), "cochrane", lr=1e-4, warmup_frac=0.03, save_every=100_000,
                  eval_every=441, seed=seed, gradient_checkpointing=True, **kw))
PY
}
log "pilot stage 1 (5 steps, 256 val records)"
stage1 pilot > runs/title/logs/9b_pilot.log 2>&1 || { log "pilot FAILED"; exit 1; }
log "pilot done; seed $s stage 1"
stage1 "" > runs/title/logs/9b_stage1_seed$s.log 2>&1 || { log "seed $s stage 1 FAILED"; exit 1; }
log "seed $s stage 2"
.venv/bin/python scripts/stage2_continued.py --size 9B --seed $s > runs/title/logs/9b_stage2_seed$s.log 2>&1 \
  || { log "seed $s stage 2 FAILED"; exit 1; }
log "seed $s vLLM val"
~/.venvs/vllm/bin/python scripts/score_vllm.py $RUN --splits val >> runs/title/logs/9b_stage2_seed$s.log 2>&1 \
  && log "seed $s done" || { log "seed $s vLLM val FAILED"; exit 1; }
for v in notitle:release titleonly:release_titleonly; do
  tag=${v%%:*}; data=${v#*:}
  log "vLLM val _$tag ($data)"
  SCREENER_DATA=$ROOT/data/$data ~/.venvs/vllm/bin/python scripts/score_vllm.py $RUN --splits val --tag _$tag \
    > runs/title/logs/9b_${tag}_seed$s.log 2>&1 && log "_$tag done" || log "_$tag FAILED"
done
log "all done"
