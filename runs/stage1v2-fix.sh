#!/bin/bash
# Replace the 420 baseline texts with double spaces by their NCBI efetch versions (NCBI collapses the spaces; the
# release downloads from NCBI), then rerun the local v2 pipeline steps. Downloads throttled (scripts/throttled.py).
set -euo pipefail
cd "$(dirname "$0")/.."
ROOT=$PWD; LOG=runs/stage1v2.log
log() { echo "$(date '+%F %T') $1" >> $LOG; }
export COCHRANE_DIR=$ROOT/data/processed/cochrane_v2 SCREENER_DATA=$ROOT/data/release
.venv/bin/python scripts/throttled.py scripts/refetch_ncbi.py runs/stage1v2-doublespace.json > runs/stage1v2.fix.out 2>&1
log "double-space fix: $(grep -v throttled runs/stage1v2.fix.out | tail -1)"
.venv/bin/python scripts/throttled.py scripts/prepare_cochrane_data.py --v2 --min-included 1 > runs/stage1v2.prepare.out 2>&1 && log "prepare (2) done"
.venv/bin/python scripts/throttled.py scripts/cochrane_negatives.py --rank 10 --per-positive 3 > runs/stage1v2.negatives.out 2>&1 && log "negatives (2) done"
.venv/bin/python scripts/build_cochrane_train.py --neg-per-pos 1 --release-guard > runs/stage1v2.build.out 2>&1 \
  && log "build (2) done: $(grep -E '"reviews_kept"|"records"|"positives"|"negatives"' runs/stage1v2.build.out | tr -d ' \n')"
