#!/bin/bash
# PubMedQA transfer check (user, 2026-12-01): the frozen fine-tuned models and the untrained OneJev models of the paper
# tables, on the 500 PQA-L test items (reasoning-required, 3-option Choice; rows: scripts/pubmedqa_rows.py, prompt
# fixed before scoring). Scored once per model. Pilot first: base 0.8B on 20 items (tag _pilot); stops if the pilot
# scores are not valid probabilities. Waits for the first free GPU (both were running the title ablation at start).
#   setsid nohup bash runs/pubmedqa.sh > runs/pubmedqa.nohup 2>&1 &      log: runs/pubmedqa.log
set -uo pipefail
cd "$(dirname "$0")/.."
ROOT=$PWD; LOG=runs/pubmedqa.log
log() { echo "$(date -u '+%F %T') UTC $1" >> $LOG; }
export SCREENER_DATA=$ROOT/data/release SCREENER_RUNS=$ROOT/runs/final ONEJEV=$ROOT/external/OneJev HF_HUB_OFFLINE=1
export CUDA_DEVICE_ORDER=PCI_BUS_ID
PY=~/.venvs/vllm/bin/python
log "waiting for a free GPU"
while :; do
  for g in 0 1; do
    # free = no process on the GPU and no title-ablation script still holding it (it frees the GPU between stages)
    owner=0
    for p in $(pgrep -f "runs/title-seed.sh|runs/title-ablation.sh"); do
      tr '\0' '\n' < /proc/$p/environ 2>/dev/null | grep -qx "GPU=$g" && owner=1
    done
    if [ $owner = 0 ] && [ -z "$(nvidia-smi -i $g --query-compute-apps=pid --format=csv,noheader)" ]; then GPU=$g; break 2; fi
  done
  sleep 60
done
export CUDA_VISIBLE_DEVICES=$GPU
log "GPU $GPU free; pilot"
$PY scripts/score_vllm_pubmedqa.py base_0.8B_seed0 --limit 20 --tag _pilot >> runs/pubmedqa.pilot.log 2>&1 || { log "pilot FAILED"; exit 1; }
$PY - <<'EOF' || { log "pilot scores invalid"; exit 1; }
import pandas as pd
d = pd.read_json("runs/final/base_0.8B_seed0/vllm_pubmedqa_pilot/test_scores.jsonl", lines=True)
p = d[["p_yes", "p_no", "p_maybe"]]
assert len(d) == 20 and p.notna().all().all() and ((p.sum(1) - 1).abs() < 1e-4).all()
print(d.assign(pred=p.idxmax(1).str[2:])[["label", "pred", "p_yes", "p_no", "p_maybe"]])
EOF
log "pilot ok"
for run in base_0.8B_seed0 base_4B_seed0 base_9B_seed0 \
           0.8B_cochrane_lr0.0001_dta_cont_seed{1,2,3} 4B_cochrane_lr0.0001_dta_cont_seed1 9B_cochrane_lr0.0001_dta_cont_seed1; do
  log "start $run"
  $PY scripts/score_vllm_pubmedqa.py $run >> runs/pubmedqa.$run.log 2>&1 && log "$run done" || log "$run FAILED (runs/pubmedqa.$run.log)"
done
.venv/bin/python scripts/pubmedqa_report.py >> $LOG 2>&1 && log "report written" || log "report FAILED"
log "all done"
