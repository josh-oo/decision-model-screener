#!/bin/bash
# retrain-test2.sh: takes over from retrain-test.sh (stopped 2026-11-30 ~00:15 CET while 9B val and reranker seed 2
# training ran; user: rearrange). Changes: the 9B test runs on GPU 1 (after its tests), so GPU 0 does 9B val ->
# reranker seed 3 -> its test; each lane writes "lane<g> done" so runs/reranker-large.sh starts per GPU.
# Original header:
# Continued-adapter recipe (user, 2026-11-29; FINDINGS 45): finish stage 2 of the 4B and 9B (started by
# runs/retrain-continued.sh, whose queue was stopped: no lr ablation), train the fine-tuned Qwen3-Reranker-0.6B with the
# same strategy (seeds 1-2: stage 2 continued from their stage-1 adapters; seed 3 in full), val in vLLM, then score
# test + test_other once per frozen model (all 31 test reviews). No PubMed / dense scoring (user).
# Test only after a val sanity gate (vLLM val MAP abs >= 45; all of these models are at 56-66).
#   GPU 0: 9B val -> reranker seed 3 (train + val) -> test: 9B, reranker seed 3
#   GPU 1: 4B val -> reranker seeds 1, 2 stage 2 (+ val) -> test: 0.8B seeds 1-3, 4B, reranker seeds 1, 2
#   setsid nohup bash runs/retrain-test.sh > runs/final/logs/retrain-test.nohup 2>&1 &     log: runs/final/logs/retrain-test.log
set -uo pipefail
cd "$(dirname "$0")/.."
ROOT=$PWD; LOG=runs/final/logs/retrain-test.log   # same log as retrain-test.sh
log() { echo "$(date '+%F %T') $1" >> $LOG; }
export SCREENER_DATA=$ROOT/data/release SCREENER_RUNS=$ROOT/runs/final ONEJEV=$ROOT/external/OneJev HF_HUB_OFFLINE=1
export CUDA_DEVICE_ORDER=PCI_BUS_ID PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True
VLLM=~/.venvs/vllm/bin/python
free_gpu() {   # free twice, 30 s apart (the night baseline job polls the same GPUs)
  while true; do
    until [ -z "$(nvidia-smi -i $1 --query-compute-apps=pid --format=csv,noheader)" ]; do sleep 60; done
    sleep 30; [ -z "$(nvidia-smi -i $1 --query-compute-apps=pid --format=csv,noheader)" ] && return
  done
}
val_ok() {   # $1 = val_scores.jsonl; vLLM val MAP abs >= 45
  .venv/bin/python -c "
import sys, pandas as pd; sys.path.insert(0, 'release')
from screener.metrics import per_review
d = per_review(pd.read_json('$1', lines=True)); m = d[(d.level == 'abstract') & (d.metric == 'MAP')].value.mean()
print(f'val MAP abs {m:.1f}'); sys.exit(0 if m >= 45 else 1)" >> $LOG 2>&1
}
ours_val() { local gpu=$1 run=$2
  [ -f runs/final/$run/merged/adapter/config.json ] || { log "$run not trained/merged: FAILED"; return 1; }
  free_gpu $gpu; log "GPU $gpu vLLM val $run"
  CUDA_VISIBLE_DEVICES=$gpu $VLLM scripts/score_vllm.py $run --splits val >> runs/final/logs/retrain-test.$run.log 2>&1 \
    && log "$run val done" || log "$run val FAILED"
}
ours_test() { local gpu=$1 run=$2
  val_ok runs/final/$run/vllm/val_scores.jsonl || { log "$run val gate FAILED, test not scored"; return 1; }
  free_gpu $gpu; log "GPU $gpu test $run"
  CUDA_VISIBLE_DEVICES=$gpu $VLLM scripts/score_vllm.py $run --splits test test_other >> runs/final/logs/retrain-test.$run.log 2>&1 \
    && log "$run test done" || log "$run test FAILED"
}
rr_train() { local gpu=$1 s=$2
  free_gpu $gpu; log "GPU $gpu reranker 0.6B seed $s train"
  CUDA_VISIBLE_DEVICES=$gpu .venv/bin/python scripts/train_reranker.py --size 0.6B --seed $s > runs/reranker_ft/logs/train_cont_seed$s.log 2>&1 \
    || { log "reranker seed $s train FAILED"; return 1; }
  log "GPU $gpu reranker 0.6B seed $s val"
  CUDA_VISIBLE_DEVICES=$gpu $VLLM scripts/score_baseline_vllm.py reranker runs/reranker_ft/qwen3-reranker-0.6b-ft_seed$s/stage2cont/merged \
    qwen3-reranker-0.6b-ft-cont_seed$s --splits val > runs/reranker_ft/logs/score_cont_seed$s.val.log 2>&1 \
    && log "reranker seed $s val done" || log "reranker seed $s val FAILED"
}
rr_test() { local gpu=$1 s=$2 name=qwen3-reranker-0.6b-ft-cont_seed$2
  val_ok runs/baselines/$name/vllm/val_scores.jsonl || { log "$name val gate FAILED, test not scored"; return 1; }
  free_gpu $gpu; log "GPU $gpu test $name"
  CUDA_VISIBLE_DEVICES=$gpu $VLLM scripts/score_baseline_vllm.py reranker runs/reranker_ft/qwen3-reranker-0.6b-ft_seed$s/stage2cont/merged \
    $name --splits test test_other > runs/reranker_ft/logs/score_cont_seed$s.test.log 2>&1 && log "$name test done" || log "$name test FAILED"
}

rr_val() { local gpu=$1 s=$2 name=qwen3-reranker-0.6b-ft-cont_seed$2   # for seed 2, trained under retrain-test.sh
  while pgrep -f "train_reranker.py --size 0.6B --seed $s" > /dev/null; do sleep 60; done
  [ -f runs/reranker_ft/qwen3-reranker-0.6b-ft_seed$s/stage2cont/merged/config.json ] || { log "reranker seed $s train FAILED"; return 1; }
  [ -f runs/baselines/$name/vllm/val_scores.jsonl ] && return 0
  free_gpu $gpu; log "GPU $gpu reranker 0.6B seed $s val"
  CUDA_VISIBLE_DEVICES=$gpu $VLLM scripts/score_baseline_vllm.py reranker runs/reranker_ft/qwen3-reranker-0.6b-ft_seed$s/stage2cont/merged \
    $name --splits val > runs/reranker_ft/logs/score_cont_seed$s.val.log 2>&1 && log "reranker seed $s val done" || log "reranker seed $s val FAILED"
}
NINE=9B_cochrane_lr0.0001_dta_cont_seed1
lane0() {
  while pgrep -f "stage2_continued.py --size 9B" > /dev/null; do sleep 60; done
  ours_val 0 $NINE
  rr_train 0 3
  rr_test 0 3
  log "lane0 done"
}
lane1() {
  rr_val 1 2
  for s in 1 2 3; do ours_test 1 0.8B_cochrane_lr0.0001_dta_cont_seed$s; done
  ours_test 1 4B_cochrane_lr0.0001_dta_cont_seed1
  rr_test 1 1; rr_test 1 2
  until [ -f runs/final/$NINE/vllm/val_scores.jsonl ] || grep -q "$NINE val FAILED\|$NINE not trained" $LOG; do sleep 60; done
  ours_test 1 $NINE
  log "lane1 done"
}
log "retrain-test2.sh takes over (9B test on GPU 1)"
lane0 & P0=$!; lane1 & P1=$!
wait $P0 $P1
log "all done"
