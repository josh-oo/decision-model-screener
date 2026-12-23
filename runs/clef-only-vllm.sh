#!/bin/bash
# Val scores of the CLEF-TAR-only ablation (appendix tab:clef-only) with vLLM, as every other table (user 2026-12-01:
# Table 5 and 6 must report the same val numbers; the in-training PyTorch scores gave ours 76.8 WSS abs vs 76.6 in vLLM).
# Six 0.8B runs (1 epoch and 2,600 steps, seeds 1-3): merge on CPU, then vLLM val on the first free GPU. Val only.
#   setsid nohup bash runs/clef-only-vllm.sh > runs/final/logs/clef-only-vllm.nohup 2>&1 &   log: runs/final/logs/clef-only-vllm.log
set -uo pipefail
cd "$(dirname "$0")/.."
ROOT=$PWD; LOG=runs/final/logs/clef-only-vllm.log
log() { echo "$(date '+%F %T') $1" >> $LOG; }
export SCREENER_DATA=$ROOT/data/release SCREENER_RUNS=$ROOT/runs/final ONEJEV=$ROOT/external/OneJev HF_HUB_OFFLINE=1
export CUDA_DEVICE_ORDER=PCI_BUS_ID
free_gpu() { while true; do for g in 0 1; do
  [ -z "$(nvidia-smi -i $g --query-compute-apps=pid --format=csv,noheader)" ] && { echo $g; return; }; done; sleep 60; done; }

RUNS_="0.8B_base_dta_seed1 0.8B_base_dta_seed2 0.8B_base_dta_seed3 0.8B_base_dta_2600steps_seed1 0.8B_base_dta_2600steps_seed2 0.8B_base_dta_2600steps_seed3"
for run in $RUNS_; do
  log "merge $run"
  .venv/bin/python -c "import sys; sys.path.insert(0, 'release'); from screener import model; print(model.merge('$run', model.base_model('0.8B')))" \
    >> runs/final/logs/clef-only-vllm.$run.log 2>&1 || { log "$run merge FAILED"; exit 1; }
done
for run in $RUNS_; do
  gpu=$(free_gpu); log "GPU $gpu vLLM val $run"
  CUDA_VISIBLE_DEVICES=$gpu ~/.venvs/vllm/bin/python scripts/score_vllm.py $run --splits val >> runs/final/logs/clef-only-vllm.$run.log 2>&1 \
    || { log "$run vLLM val FAILED"; exit 1; }
done
OUT=results/continued/clef_only_cont_vllm.txt
{ .venv/bin/python scripts/ci_run_sets.py --vllm "final/0.8B_cochrane_lr0.0001_dta_cont_seed{s}" "final/0.8B_base_dta_seed{s}" "final/0.8B_base_dta_2600steps_seed{s}"
  echo; echo "== same steps vs ours (continued, vLLM)"
  .venv/bin/python scripts/compare_run_sets.py --a "final/0.8B_base_dta_2600steps_seed{s}" --b "final/0.8B_cochrane_lr0.0001_dta_cont_seed{s}" --scores vllm
  echo; echo "== 1 epoch vs ours (continued, vLLM)"
  .venv/bin/python scripts/compare_run_sets.py --a "final/0.8B_base_dta_seed{s}" --b "final/0.8B_cochrane_lr0.0001_dta_cont_seed{s}" --scores vllm
} > $OUT 2>&1 && log "all done -> $OUT" || log "metrics FAILED"
