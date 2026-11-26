#!/usr/bin/env bash
# GEPA optimization of the selection criteria (scripts/gepa_criteria.py), scored by the 0.8B KD slot model.
# train/val = u6 (70/30), test = u7 (pure_dataset_splits.csv), scored once. Output: runs/gepa-criteria/<name>/best_criteria.txt
#
#   bash runs/gepa-criteria.sh seed     # seed criteria on train + val (GPU only, no API)
#   bash runs/gepa-criteria.sh pilot    # 10 reflection calls through OpenRouter, to check cost and behaviour
#   bash runs/gepa-criteria.sh full     # full budget (ask first: OpenRouter credits)
#   bash runs/gepa-criteria.sh test     # seed + best criteria on u7, once, after full
set -euo pipefail
cd "$(dirname "$0")/.."
GPU=${GPU:-0}
case "${1:?seed|pilot|full|test}" in
  seed)  .venv/bin/python scripts/gepa_criteria.py --name 0.8b-kd__seed0 --gpu "$GPU" --score-only ;;
  pilot) .venv/bin/python scripts/gepa_criteria.py --name 0.8b-kd__sonnet-5.5__seed0__pilot --reflection-lm anthropic/claude-sonnet-5.5 --gpu "$GPU" --max-proposals 10 ;;
  full)  .venv/bin/python scripts/gepa_criteria.py --name 0.8b-kd__seed0 --gpu "$GPU" --max-proposals 100 ;;
  test)  .venv/bin/python scripts/gepa_criteria.py --name 0.8b-kd__seed0 --gpu "$GPU" --test ;;
esac
