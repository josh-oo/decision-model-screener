#!/bin/bash
# Resume runs/stage1v2.sh from the baseline fill (first attempt failed on the check sample, 2026-11-26 12:38).
set -euo pipefail
cd "$(dirname "$0")/.."
ROOT=$PWD; LOG=runs/stage1v2.log
log() { echo "$(date '+%F %T') $1" >> $LOG; }
export COCHRANE_DIR=$ROOT/data/processed/cochrane_v2 SCREENER_DATA=$ROOT/data/release
log "resume: baseline fill"
.venv/bin/python scripts/baseline_cache_fill.py runs/stage1v2-want.json --check 1000 > runs/stage1v2.fill.out 2>&1 \
  && log "baseline fill done" || { log "baseline fill FAILED"; exit 1; }
.venv/bin/python scripts/throttled.py scripts/prepare_cochrane_data.py --v2 --min-included 1 > runs/stage1v2.prepare.out 2>&1 \
  && log "prepare done" || { log "prepare FAILED"; exit 1; }
.venv/bin/python scripts/throttled.py scripts/cochrane_negatives.py --rank 10 --per-positive 3 > runs/stage1v2.negatives.out 2>&1 \
  && log "negatives done" || { log "negatives FAILED"; exit 1; }
.venv/bin/python scripts/build_cochrane_train.py --neg-per-pos 1 --release-guard > runs/stage1v2.build.out 2>&1 \
  && log "build done: $(grep -E '"reviews_kept"|"records"|"positives"|"negatives"' runs/stage1v2.build.out | tr -d ' \n')" || { log "build FAILED"; exit 1; }
