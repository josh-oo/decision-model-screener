#!/bin/bash
# Trains and evaluates PicoJev and the training-data ablation. TRAIN and VLLM are the two Python environments (README).
#   GPU=0 TRAIN=.venv VLLM=.venv-vllm bash reproduce.sh
set -euo pipefail
cd "$(dirname "$0")"
GPU=${GPU:-0} TRAIN=$(realpath "${TRAIN:-.venv}") VLLM=$(realpath "${VLLM:-.venv-vllm}")
mkdir -p runs/notebooks && cd notebooks
run() { local env=$1 nb=$2 tag=$3; shift 3; "$env/bin/papermill" "$nb.ipynb" "../runs/notebooks/${nb}_$tag.ipynb" -k python3 "$@"; }

run "$TRAIN" 1_data all
for s in 1 2 3; do run "$TRAIN" 2_train 0.8B_seed$s -p gpu "$GPU" -p size 0.8B -p seed $s; done
for size in 4B 9B; do run "$TRAIN" 2_train $size -p gpu "$GPU" -p size $size; done
run "$VLLM" 3_evaluate test -p gpu "$GPU"

# ablation: one training stage only, validation reviews
for s in 1 2 3; do
  run "$TRAIN" 2_train clef_seed$s -p gpu "$GPU" -p seed $s -p pretrain False
  run "$TRAIN" 2_train clef2600_seed$s -p gpu "$GPU" -p seed $s -p pretrain False -p max_steps 2600
done
run "$VLLM" 3_evaluate val -p gpu "$GPU" -y '
split: val
systems:
  PicoJev-0.8B: [PicoJev-0.8B_seed1, PicoJev-0.8B_seed2, PicoJev-0.8B_seed3]
  Cochrane-only-0.8B: [Cochrane-only-0.8B_seed1, Cochrane-only-0.8B_seed2, Cochrane-only-0.8B_seed3]
  CLEF-only-0.8B: [CLEF-only-0.8B_seed1, CLEF-only-0.8B_seed2, CLEF-only-0.8B_seed3]
  CLEF-only-2600steps-0.8B: [CLEF-only-0.8B_2600steps_seed1, CLEF-only-0.8B_2600steps_seed2, CLEF-only-0.8B_2600steps_seed3]
'
