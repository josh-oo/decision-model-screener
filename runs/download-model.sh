#!/bin/bash
# Download one HF model into data/models/<name> (user-approved by-day downloads are capped, AGENTS.md):
# 1. pins the revision: data/models/_meta/<name>.json (model info) and <name>.tree.json (file list with LFS sha256),
#    unless they exist; 2. small files (configs, tokenizer) at that revision; 3. weights (*.safetensors) with curl,
#    capped at RATE, resumable, sha256 checked. Files that pass the checksum are skipped.
#   setsid nohup bash runs/download-model.sh Qwen/Qwen3-Reranker-8B 6M > runs/baselines/logs/download-Qwen3-Reranker-8B.log 2>&1 &
# (2026-11-29, user: Qwen3-Reranker-8B by day at 6 MB/s)
set -uo pipefail
cd "$(dirname "$0")/.."
repo=$1 RATE=${2:-2M} n=$(basename $1)
log() { echo "$(date -u '+%F %T') UTC $1"; }
mkdir -p data/models/$n data/models/_meta
if [ ! -f data/models/_meta/$n.json ]; then
  curl -sSf "https://huggingface.co/api/models/$repo" -o data/models/_meta/$n.json || { log "model info failed"; exit 1; }
  sha=$(python3 -c "import json;print(json.load(open('data/models/_meta/$n.json'))['sha'])")
  curl -sSf "https://huggingface.co/api/models/$repo/tree/$sha?recursive=true" -o data/models/_meta/$n.tree.json \
    || { log "file list failed"; exit 1; }
fi
sha=$(python3 -c "import json;print(json.load(open('data/models/_meta/$n.json'))['sha'])")
log "$repo @ $sha, rate $RATE"
python3 -c "
import json
for f in json.load(open('data/models/_meta/$n.tree.json')):
    if f['type'] == 'file': print(f['path'], (f.get('lfs') or {}).get('oid', '-'))" | while read -r f oid; do
  mkdir -p "$(dirname data/models/$n/$f)"
  if [ "$oid" = "-" ]; then   # small git file
    [ -f data/models/$n/$f ] || curl -sSfL -o data/models/$n/$f "https://huggingface.co/$repo/resolve/$sha/$f" \
      || { log "$f failed"; exit 1; }
    continue
  fi
  if [ -f data/models/$n/$f ] && echo "$oid  data/models/$n/$f" | sha256sum -c --quiet 2>/dev/null; then
    log "$f already downloaded"; continue
  fi
  log "download $f"
  for i in $(seq 1 50); do
    curl -sSfL -C - --limit-rate $RATE -o data/models/$n/$f "https://huggingface.co/$repo/resolve/$sha/$f" && break
    log "$f attempt $i failed, retrying in 60 s"; sleep 60
  done
  echo "$oid  data/models/$n/$f" | sha256sum -c --quiet && log "$f ok" || { log "checksum mismatch $f"; exit 1; }
done
log "done"
