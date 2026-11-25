#!/bin/bash
# Every run behind the paper's results, in order (one GPU: GPU=0 bash reproduce.sh). Executed notebooks go to
# runs/notebooks/. Test scores come last, from 4_evaluate.ipynb with the frozen runs in `test_runs`.
set -euo pipefail
cd "$(dirname "$0")/notebooks"
GPU=${GPU:-0}
mkdir -p ../runs/notebooks
run() { local nb=$1 tag=$2; shift 2; papermill -k python3 "$nb" "../runs/notebooks/${nb%.ipynb}_$tag.ipynb" -p gpu "$GPU" "$@"; }

papermill -k python3 1_data.ipynb ../runs/notebooks/1_data.ipynb

for s in 1 2 3; do run 2_train.ipynb 0.8B_seed$s -p size 0.8B -p seed $s; done
run 2_train.ipynb 4B_seed1 -p size 4B -p seed 1
run 2_train.ipynb 9B_seed1 -p size 9B -p seed 1 -p save_every 352

run 3_distill.ipynb 9B -p teacher 9B_cochrane_dta_seed1 -p out cochrane_kd
for s in 1 2 3; do run 2_train.ipynb 0.8B_kd_seed$s -p size 0.8B -p seed $s -p stage1 cochrane_kd; done
run 2_train.ipynb 4B_kd_seed1 -p size 4B -p seed 1 -p stage1 cochrane_kd

run 4_evaluate.ipynb val
