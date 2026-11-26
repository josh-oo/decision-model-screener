#!/bin/bash
# Queue on GPU 1 (2026-11-22): three-level seed 1, then seeds 2-3 of binary and three-level CLEF cross-fit.
cd /home/josh/experiments/decision-model-screener
TL=__tl0.5 SEED=1 runs/clef-crossfit.sh || exit 1
for S in 2 3; do
  TL= SEED=$S runs/clef-crossfit.sh || exit 1
  TL=__tl0.5 SEED=$S runs/clef-crossfit.sh || exit 1
done
echo "$(date '+%F %T') queue done" >> runs/clef-crossfit.log
