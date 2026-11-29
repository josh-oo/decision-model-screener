#!/bin/bash
# Pyramid metrics and MedCPT per review (user, 2026-11-28), after the vLLM scoring of the final models
# (runs/test-final.sh). CPU only. Output: results/pyramid/ (report.md, summary.csv, per_review_*.csv,
# medcpt_per_review.md).
#   setsid nohup bash runs/pyramid-after-test.sh > runs/pyramid-after-test.nohup 2>&1 &      log: runs/final-retrain.log
set -uo pipefail
cd "$(dirname "$0")/.."
LOG=runs/final-retrain.log
log() { echo "$(date '+%F %T') $1" >> $LOG; }
log "pyramid queued (waits for the vLLM test scoring)"
until grep -q "test scoring (vLLM) done" $LOG; do sleep 120; done
.venv/bin/python scripts/medcpt_report.py > results/pyramid-medcpt.log 2>&1 \
  && log "MedCPT per review done: results/pyramid/medcpt_per_review.md" || log "MedCPT per review FAILED (results/pyramid-medcpt.log)"
.venv/bin/python scripts/pyramid.py > results/pyramid.log 2>&1 \
  && log "pyramid done: results/pyramid/report.md" || log "pyramid FAILED (results/pyramid.log)"
