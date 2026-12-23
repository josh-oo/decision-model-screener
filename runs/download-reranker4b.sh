#!/bin/bash
# Qwen3-Reranker-4B weights by day (user, 2026-11-29: "limited to 5 MB/s"), download only: pinned revision
# (data/models/_meta/Qwen3-Reranker-4B.json), resumable, LFS sha256 checked. runs/baselines-qwen.sh skips the files
# once they pass the checksum and scores the model tonight.
#   setsid nohup bash runs/download-reranker4b.sh > runs/baselines/logs/download-reranker4b.log 2>&1 &
set -uo pipefail
cd "$(dirname "$0")/.."
n=Qwen3-Reranker-4B RATE=${RATE:-5M}
log() { echo "$(date -u '+%F %T') UTC $1"; }
repo=$(python3 -c "import json;print(json.load(open('data/models/_meta/$n.json'))['id'])")
sha=$(python3 -c "import json;print(json.load(open('data/models/_meta/$n.json'))['sha'])")
python3 -c "
import json
for f in json.load(open('data/models/_meta/$n.tree.json')):
    if f['type'] == 'file' and f['path'].endswith('.safetensors'):
        print(f['path'], f['lfs']['oid'])" | while read -r f oid; do
  if [ -f data/models/$n/$f ] && echo "$oid  data/models/$n/$f" | sha256sum -c --quiet 2>/dev/null; then
    log "$f already downloaded"; continue
  fi
  log "download $f at $RATE"
  for i in $(seq 1 50); do
    curl -sSfL -C - --limit-rate $RATE -o data/models/$n/$f "https://huggingface.co/$repo/resolve/$sha/$f" && break
    log "$f attempt $i failed, retrying in 60 s"; sleep 60
  done
  echo "$oid  data/models/$n/$f" | sha256sum -c --quiet && log "$f ok" || { log "checksum mismatch $f"; exit 1; }
done
log "done"
