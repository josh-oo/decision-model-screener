#!/bin/bash
# Zero-shot baselines (user, 2026-11-29): Qwen3-Reranker 0.6B / 4B and Qwen3.5 0.8B / 4B / 9B prompted for yes/no.
# No training; prompts fixed before scoring (scripts/score_baseline_vllm.py). Val (17) and all 31 test reviews
# (benchmark test + test_other), each split scored once per model.
# 1. waits until 23:00 server time (UTC; AGENTS.md: large downloads only 23:00-05:00), then downloads the weight files
#    (about 40 GB) with curl: pinned revisions (data/models/_meta/<name>.json), resumable, LFS sha256 checked.
#    Configs and tokenizers were fetched by day (small files).
# 2. pilot per model: 2,000 val records (runs/baselines/<name>/vllm_pilot), must give finite and varied scores.
# 3. full scoring, one model per GPU at a time (clean timings): GPU 0: 9B, 0.8B; GPU 1: 4B, Reranker-4B, Reranker-0.6B.
#   setsid nohup bash runs/baselines-qwen.sh > runs/baselines/logs/qwen.log 2>&1 &
# By day, only with the user's OK and capped (AGENTS.md): NOW=1 RATE=2M MODELS="Qwen3-Reranker-0.6B Qwen3.5-0.8B"
#   (user, 2026-11-29: the two small models, about 3 GB, by day). Finished files (sha256 ok) are not downloaded again.
set -uo pipefail
cd "$(dirname "$0")/.."
ROOT=$PWD
PY=~/.venvs/vllm/bin/python
export CUDA_DEVICE_ORDER=PCI_BUS_ID
log() { echo "$(date -u '+%F %T') UTC $1"; }

MODELS=${MODELS:-"Qwen3-Reranker-0.6B Qwen3.5-0.8B Qwen3-Reranker-4B Qwen3.5-4B Qwen3.5-9B"}   # small first
NOW=${NOW:-0}

now=$(date -u +%H)
if [ "$NOW" != 1 ] && [ "$now" -ge 5 ] && [ "$now" -lt 23 ]; then
  wait_s=$(( $(date -u -d 'today 23:00' +%s) - $(date -u +%s) ))
  log "waiting ${wait_s}s until 23:00 UTC for the downloads"
  sleep $wait_s
fi

download() {   # $1 = model name; weight files only
  local n=$1 repo sha
  repo=$($PY -c "import json;print(json.load(open('data/models/_meta/$n.json'))['id'])")
  sha=$($PY -c "import json;print(json.load(open('data/models/_meta/$n.json'))['sha'])")
  $PY -c "
import json
for f in json.load(open('data/models/_meta/$n.tree.json')):
    if f['type'] == 'file' and f['path'].endswith('.safetensors'):
        print(f['path'], f['lfs']['oid'])" | while read -r f oid; do
    if [ -f data/models/$n/$f ] && echo "$oid  data/models/$n/$f" | sha256sum -c --quiet 2>/dev/null; then
      log "$n/$f already downloaded"; continue
    fi
    for i in $(seq 1 50); do
      if [ "$NOW" != 1 ] && [ "$(date -u +%H)" -ge 5 ] && [ "$(date -u +%H)" -lt 23 ]; then
        log "05:00 UTC reached, download of $n/$f stopped (resume tonight)"; return 1
      fi
      curl -sSfL -C - --limit-rate ${RATE:-6M} -o data/models/$n/$f "https://huggingface.co/$repo/resolve/$sha/$f" && break
      log "$n/$f attempt $i failed, retrying in 60 s"; sleep 60
    done
    echo "$oid  data/models/$n/$f" | sha256sum -c --quiet || { log "checksum mismatch $n/$f"; return 1; }
  done
}

for n in $MODELS; do
  log "download $n"
  download $n || { log "download $n failed"; exit 1; }
done
log "downloads done"

kind() { case $1 in Qwen3-Reranker*) echo reranker;; *) echo prompted;; esac; }
name() { case $1 in Qwen3-Reranker*) echo "${1,,}";; *) echo "${1,,}-prompted";; esac; }

wait_gpu() {   # never start on a GPU another process uses
  while [ "$(nvidia-smi -i $1 --query-compute-apps=pid --format=csv,noheader | wc -l)" -gt 0 ]; do
    log "GPU $1 busy, waiting"; sleep 300
  done
}

score() {   # $1 = GPU, rest = models
  local gpu=$1; shift
  for n in "$@"; do
    wait_gpu $gpu
    log "GPU $gpu pilot $n"
    CUDA_VISIBLE_DEVICES=$gpu $PY scripts/score_baseline_vllm.py $(kind $n) data/models/$n $(name $n) \
      --splits val --limit 2000 --tag _pilot || { log "pilot $n failed"; continue; }
    $PY - "$(name $n)" <<'EOF' || { log "pilot check $n failed, not scoring it"; continue; }
import json, sys
rec = json.loads(open(f"runs/baselines/{sys.argv[1]}/vllm_pilot/speed.jsonl").read().splitlines()[-1])
print(sys.argv[1], "pilot: distinct p", rec["distinct_p"], "rec/s", rec["records_per_s"])
assert rec["distinct_p"] > 200, "scores barely vary"
EOF
    log "GPU $gpu score $n"
    CUDA_VISIBLE_DEVICES=$gpu $PY scripts/score_baseline_vllm.py $(kind $n) data/models/$n $(name $n) \
      --splits val test test_other || log "scoring $n failed"
  done
}

mkdir -p runs/baselines
pick() { for m in "$@"; do case " $MODELS " in *" $m "*) echo -n "$m ";; esac; done; }
score 0 $(pick Qwen3.5-9B Qwen3.5-0.8B) >> runs/baselines/logs/gpu0.log 2>&1 &
score 1 $(pick Qwen3.5-4B Qwen3-Reranker-4B Qwen3-Reranker-0.6B) >> runs/baselines/logs/gpu1.log 2>&1 &
wait
log "all done"
