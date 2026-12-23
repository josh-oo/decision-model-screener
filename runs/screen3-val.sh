#!/bin/bash
# Screening as a three-option question (include / unclear / exclude), frozen models, no training, val only (user
# 2026-12-03; design: scripts/screen3_score.py, paper/NOTES.md 2026-12-03). GPU 1 (GPU 0 in use by another process).
# Pilot: CD010355, 0.8B ft seed 1 (runs/screen3/logs/pilot.log, tag _pilot, not used).
#   setsid nohup bash runs/screen3-val.sh > runs/screen3/logs/val.nohup 2>&1 &
cd "$(dirname "$0")/.."
export SCREENER_DATA=$PWD/data/release SCREENER_RUNS=$PWD/runs/final ONEJEV=$PWD/external/OneJev HF_HUB_OFFLINE=1 \
  CUDA_DEVICE_ORDER=PCI_BUS_ID CUDA_VISIBLE_DEVICES=1
for r in base_0.8B_seed0 0.8B_cochrane_lr0.0001_dta_cont_seed1 0.8B_cochrane_lr0.0001_dta_cont_seed2 \
         0.8B_cochrane_lr0.0001_dta_cont_seed3 base_4B_seed0 4B_cochrane_lr0.0001_dta_cont_seed1 base_9B_seed0 \
         9B_cochrane_lr0.0001_dta_cont_seed1; do
  while [ "$(nvidia-smi -i 1 --query-compute-apps=pid --format=csv,noheader | wc -l)" -gt 0 ]; do sleep 60; done
  echo "$(date -u '+%F %T') UTC start $r"
  ~/.venvs/vllm/bin/python scripts/screen3_score.py $r > runs/screen3/logs/val_$r.log 2>&1 || echo "FAILED $r"
done
echo "$(date -u '+%F %T') UTC all done"
