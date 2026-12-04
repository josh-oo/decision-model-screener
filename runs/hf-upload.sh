#!/bin/bash
# Upload the final adapters to private HF repos josh-oo/screener-{0.8B,4B,9B} (user, 2026-11-29): 0.8B seed 1 (not
# selected), 4B and 9B seed 1 right after their stage 2 has finished; uploads only between 23:00 and 05:00 server
# time (UTC), as large downloads (AGENTS.md; user: protect the institute's network). scripts/hf_upload_adapters.py.
#   setsid nohup bash runs/hf-upload.sh > runs/hf_upload.nohup 2>&1 &      log: runs/hf_upload.log
set -uo pipefail
cd "$(dirname "$0")/.."
LOG=runs/hf_upload.log
log() { echo "$(date -u '+%F %T') UTC $1" >> $LOG; }
set -a; . ./.env; set +a
night() { local h=$(date -u +%-H); [ $h -ge 23 ] || [ $h -lt 5 ]; }
wait_night() { until night; do sleep 300; done; }
up() { local size=$1 run=$2
  # trained = stage-2 process gone and adapter + val scores written by model.train
  while pgrep -f "stage2_continued.py --size $size " > /dev/null || [ ! -f runs/final/$run/adapter/adapter_model.safetensors ] \
        || ! ls runs/final/$run/val_scores/step-*.jsonl > /dev/null 2>&1; do sleep 120; done
  for i in 1 2 3 4 5; do
    wait_night
    log "upload $size ($run)"
    .venv/bin/python scripts/hf_upload_adapters.py --size $size --run $run >> $LOG 2>&1 && { log "$size done"; return 0; }
    log "$size attempt $i failed, retrying in 10 min"; sleep 600
  done
  log "$size FAILED"
}
log "queued"
up 0.8B 0.8B_cochrane_lr0.0001_dta_cont_seed1
up 4B 4B_cochrane_lr0.0001_dta_cont_seed1
up 9B 9B_cochrane_lr0.0001_dta_cont_seed1
log "all done"
