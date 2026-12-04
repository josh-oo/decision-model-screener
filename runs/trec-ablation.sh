#!/bin/bash
# TREC CT training-data ablation (user, 2026-12-01). One factor: stage-2 data = rows/dta (current) vs rows/dta_trec
# (DTA + 14,238 TREC CT 2021 rows without 2022 trials, scripts/trec_ct_train_rows.py). Same stage-1 adapters, recipe,
# seeds 1-3, last step. Decision model 0.8B (scripts/stage2_continued.py --data dta_trec) and the equal-data control
# Qwen3-Reranker-0.6B (scripts/train_reranker.py --stage2 dta_trec; TREC rows: eligibility instruction, yes = eligible).
# Each model: screening val (vLLM) and TREC 2022 (test, once; rerankers with both fixed instructions). Screening test is
# not scored here. Starts after runs/trec-ct-test.sh, on GPU 0; pilots first (stop on failure).
#   setsid nohup bash runs/trec-ablation.sh > runs/trec-ablation.nohup 2>&1 &      log: runs/trec-ablation.log
set -uo pipefail
cd "$(dirname "$0")/.."
ROOT=$PWD; LOG=runs/trec-ablation.log
log() { echo "$(date -u '+%F %T') UTC $1" >> $LOG; }
export SCREENER_DATA=$ROOT/data/release SCREENER_RUNS=$ROOT/runs/final ONEJEV=$ROOT/external/OneJev HF_HUB_OFFLINE=1
export CUDA_DEVICE_ORDER=PCI_BUS_ID CUDA_VISIBLE_DEVICES=0 PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True
VPY=~/.venvs/vllm/bin/python; TPY=.venv/bin/python
L=runs/trec-ablation.d; mkdir -p $L
step() { local name=$1; shift; log "start $name"; "$@" >> $L/$name.log 2>&1 && log "$name done" || { log "$name FAILED ($L/$name.log)"; return 1; }; }

log "waiting for runs/trec-ct-test.sh"
while pgrep -f "runs/trec-ct-test.sh" > /dev/null; do sleep 60; done
while [ -n "$(nvidia-smi -i 0 --query-compute-apps=pid --format=csv,noheader)" ]; do sleep 60; done
log "GPU 0 free"

step pilot_decision $TPY scripts/stage2_continued.py --size 0.8B --seed 1 --data dta_trec --pilot || exit 1
step pilot_reranker $TPY scripts/train_reranker.py --size 0.6B --seed 1 --stage2 dta_trec --pilot || exit 1

for s in 1 2 3; do
  run=0.8B_cochrane_lr0.0001_dta_trec_cont_seed$s
  step train_dec_seed$s $TPY scripts/stage2_continued.py --size 0.8B --seed $s --data dta_trec && {
    step val_dec_seed$s $VPY scripts/score_vllm.py $run --splits val
    step trec_dec_seed$s $VPY scripts/score_trec_ct.py decision runs/final/$run dec_ft_trec_0.8B_seed$s --years 2022; }
  rr=qwen3-reranker-0.6b-ft-dta_trec_seed$s
  step train_rr_seed$s $TPY scripts/train_reranker.py --size 0.6B --seed $s --stage2 dta_trec && {
    step val_rr_seed$s $VPY scripts/score_baseline_vllm.py reranker runs/reranker_ft/$rr/stage2cont/merged \
      qwen3-reranker-0.6b-ft-dta_trec-cont_seed$s --splits val
    for task in relevant eligible; do
      step trec_rr_seed${s}_$task $VPY scripts/score_trec_ct.py reranker runs/reranker_ft/$rr/stage2cont/merged \
        rr_ft_trec_0.6B_seed${s}_$task --task $task --years 2022
    done; }
done

{ echo "## screening val, decision 0.8B: dta_trec vs dta"
  $TPY scripts/compare_run_sets.py --a 'final/0.8B_cochrane_lr0.0001_dta_trec_cont_seed{s}' \
    --b 'final/0.8B_cochrane_lr0.0001_dta_cont_seed{s}' --scores vllm
  echo "## screening val, reranker 0.6B: dta_trec vs dta"
  $TPY scripts/compare_run_sets.py --a 'baselines/qwen3-reranker-0.6b-ft-dta_trec-cont_seed{s}' \
    --b 'baselines/qwen3-reranker-0.6b-ft-cont_seed{s}' --scores vllm
  echo "## TREC 2022"; $TPY scripts/trec_ct_report.py; } > results/trec_ct/ablation_report.txt 2>&1 \
  && log "reports written (results/trec_ct/ablation_report.txt)" || log "reports FAILED"
log "all done"
