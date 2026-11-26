#!/bin/bash
# Stage-1 rebuild with the review rules of 2026-11-26 (paper/NOTES.md; option B: PubMed data from the local baseline,
# NCBI only for similar-article links and records newer than the baseline, all downloads <= 1.5 MB/s).
#   setsid nohup bash runs/stage1v2.sh > runs/stage1v2.nohup 2>&1 &      log: runs/stage1v2.log
set -euo pipefail
cd "$(dirname "$0")/.."
ROOT=$PWD; LOG=runs/stage1v2.log
log() { echo "$(date '+%F %T') $1" >> $LOG; }
export COCHRANE_DIR=$ROOT/data/processed/cochrane_v2 SCREENER_DATA=$ROOT/data/release
BK=/tmp/claude-1001/-home-josh-experiments-decision-model-screener/bcb89c9d-42b2-495f-9e88-caef072c49fc/scratchpad/cache-backup-stage1v2
while pgrep -f "scripts/fetch_neighbors.py" > /dev/null; do sleep 30; done  # (done 12:38)
log "neighbors: $(tail -1 runs/stage1v2-neighbors.log)"
.venv/bin/python scripts/stage1v2_want.py runs/stage1v2-want.json > runs/stage1v2.want.out 2>&1 && log "want: $(tr '\n' ' ' < runs/stage1v2.want.out)"
mkdir -p $BK; cp data/raw/pubmed_summary.jsonl data/raw/pubmed_authors.jsonl data/raw/pubmed.jsonl $BK/ && log "caches backed up to $BK"
.venv/bin/python scripts/baseline_cache_fill.py runs/stage1v2-want.json --check 3000 > runs/stage1v2.fill.out 2>&1 \
  && log "baseline fill done" || { log "baseline fill FAILED"; exit 1; }
.venv/bin/python scripts/throttled.py scripts/prepare_cochrane_data.py --v2 --min-included 1 > runs/stage1v2.prepare.out 2>&1 \
  && log "prepare done" || { log "prepare FAILED"; exit 1; }
.venv/bin/python scripts/throttled.py scripts/cochrane_negatives.py --rank 10 --per-positive 3 > runs/stage1v2.negatives.out 2>&1 \
  && log "negatives done" || { log "negatives FAILED"; exit 1; }
.venv/bin/python scripts/build_cochrane_train.py --neg-per-pos 1 --release-guard > runs/stage1v2.build.out 2>&1 \
  && log "build done: $(grep -E '"reviews_kept"|"records"|"positives"|"negatives"' runs/stage1v2.build.out | tr -d ' \n')" || { log "build FAILED"; exit 1; }
