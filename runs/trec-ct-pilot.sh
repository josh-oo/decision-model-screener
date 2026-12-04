#!/bin/bash
# TREC CT decision-vs-reranker check (paper/NOTES.md 2026-12-01): pilot only. Scores the first 300 judged 2021 pairs
# whose trial is in the first complete corpus zip (data/trec_ct_partial, scripts/trec_ct_rows.py --partial) with the
# smallest and largest untrained decision model and zero-shot reranker (tag _pilot) on GPU 0, to check the outputs and
# measure speed before the full run (asked separately). Then waits for the corpus download and builds the full rows.
#   setsid nohup bash runs/trec-ct-pilot.sh > runs/trec-ct-pilot.nohup 2>&1 &      log: runs/trec-ct-pilot.log
set -uo pipefail
cd "$(dirname "$0")/.."
ROOT=$PWD; LOG=runs/trec-ct-pilot.log
log() { echo "$(date -u '+%F %T') UTC $1" >> $LOG; }
export SCREENER_DATA=$ROOT/data/release SCREENER_RUNS=$ROOT/runs/final ONEJEV=$ROOT/external/OneJev HF_HUB_OFFLINE=1
export CUDA_DEVICE_ORDER=PCI_BUS_ID CUDA_VISIBLE_DEVICES=0
PY=~/.venvs/vllm/bin/python
while [ -n "$(nvidia-smi -i 0 --query-compute-apps=pid --format=csv,noheader)" ]; do sleep 60; done
log "GPU 0 free; pilots"
run() { log "start $3"; $PY scripts/score_trec_ct.py "$@" --years 2021 --limit 300 --tag _pilot --data data/trec_ct_partial \
          >> runs/trec-ct-pilot.$3.log 2>&1 && log "$3 done" || log "$3 FAILED"; }
run decision runs/final/base_0.8B_seed0 dec_base_0.8B
run reranker data/models/Qwen3-Reranker-0.6B rr_zs_0.6B_relevant --task relevant
run decision runs/final/base_9B_seed0 dec_base_9B
run reranker data/models/Qwen3-Reranker-8B rr_zs_8B_relevant --task relevant
cat runs/trec_ct/*_pilot/speed.jsonl >> $LOG
log "waiting for the corpus download"
while pgrep -f "curl.*ClinicalTrials.2021-04-27" > /dev/null; do sleep 30; done
for i in 1 2 3 4 5; do
  python3 -I -c "import zipfile,sys; assert zipfile.ZipFile(sys.argv[1]).testzip() is None" data/raw/trec_ct/corpus/ClinicalTrials.2021-04-27.part$i.zip || { log "part$i corrupt"; exit 1; }
done
log "corpus ok; building rows"
python3 -I scripts/trec_ct_rows.py >> $LOG 2>&1 || { log "rows FAILED"; exit 1; }
log "all done"
