#!/bin/bash
# Every run behind the paper's results, in order (one GPU: GPU=0 bash reproduce.sh). Executed notebooks go to
# runs/notebooks/. Test scores come last, from 3_evaluate.ipynb with the frozen runs in `test_runs`.
set -euo pipefail
cd "$(dirname "$0")/notebooks"
GPU=${GPU:-0}
mkdir -p ../runs/notebooks
run() { local nb=$1 tag=$2; shift 2; papermill -k python3 "$nb" "../runs/notebooks/${nb%.ipynb}_$tag.ipynb" -p gpu "$GPU" "$@"; }

papermill -k python3 1_data.ipynb ../runs/notebooks/1_data.ipynb

# the recipe: Cochrane pretraining -> CLEF TAR 2019 development set (DTA, 1:1)
for s in 1 2 3; do run 2_train.ipynb 0.8B_seed$s -p size 0.8B -p seed $s; done
run 2_train.ipynb 4B_seed1 -p size 4B -p seed 1
run 2_train.ipynb 9B_seed1 -p size 9B -p seed 1 -p save_every 352

# ablations (0.8B, 3 seeds; finished stage-1 runs are reused)
for s in 1 2 3; do run 2_train.ipynb 0.8B_1to3_seed$s -p size 0.8B -p seed $s -p stage2 dta_1to3; done
for s in 1 2 3; do run 2_train.ipynb 0.8B_nopretrain_seed$s -p size 0.8B -p seed $s -y "stage1: null" -p stage2 dta_1to3; done

run 3_evaluate.ipynb val
