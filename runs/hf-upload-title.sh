#!/bin/bash
# Upload the review-title adapters (runs/title, seed 1) to private repos josh-oo/screener-<size>-title (user, 2026-12-03).
# Uploads only 23:00-05:00 server time.   setsid nohup bash runs/hf-upload-title.sh > runs/hf_upload/title.log 2>&1 &
set -uo pipefail
cd "$(dirname "$0")/.."
h=$((10#$(date -u +%H))); while [ $h -ge 5 ] && [ $h -lt 23 ]; do sleep 300; h=$((10#$(date -u +%H))); done
set -a; . ./.env; set +a
for s in 0.8B 4B 9B; do
  echo "$(date -u '+%F %T') UTC upload $s"
  .venv/bin/python scripts/hf_upload_adapters.py --title --size $s --run ${s}_cochrane_lr0.0001_dta_cont_seed1 2>&1 | grep -v "W1203\|register_constant"
done
echo "$(date -u '+%F %T') UTC all done"
