#!/bin/bash
# Runs the five notebooks in order. TRAIN and VLLM are the two Python environments (README).
#   GPU=0 TRAIN=.venv VLLM=.venv-vllm bash reproduce.sh
set -euo pipefail
cd "$(dirname "$0")"
GPU=${GPU:-0} TRAIN=$(realpath "${TRAIN:-.venv}") VLLM=$(realpath "${VLLM:-.venv-vllm}")
mkdir -p runs/notebooks && cd notebooks
run() { local env=$1 nb=$2; shift 2; "$env/bin/papermill" "$nb.ipynb" "../runs/notebooks/$nb.ipynb" -k python3 "$@"; }

run "$TRAIN" 1_data
run "$TRAIN" 2_train -p gpu "$GPU"
run "$VLLM" 3_evaluate -p gpu "$GPU"
run "$VLLM" 4_search -p gpu "$GPU"
run "$VLLM" 5_significance
