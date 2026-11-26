#!/bin/bash
# Rate-limited download of OmniJev/OneJev-9B (18.8 GB) into the HF cache snapshot that runs/distill-onejev9b.sh uses.
# curl at a capped rate (AGENTS.md: fragile connection), resumable (-C -), LFS files checked against their sha256.
#   RATE=5M setsid nohup bash runs/download-onejev9b.sh > runs/download-onejev9b/log.txt 2>&1 &
set -euo pipefail
REPO=OmniJev/OneJev-9B
REV=da3299f5c93868150ef4aecaf278098f0c3bd448   # checked 2026-11-24 (= main, last modified 2026-10-16)
HUB=$HOME/.cache/huggingface/hub/models--OmniJev--OneJev-9B
DIR=$HUB/snapshots/$REV
mkdir -p "$DIR" "$HUB/refs"
echo -n $REV > "$HUB/refs/main"
for f in .gitattributes config.json generation_config.json chat_template.jinja processor_config.json \
         tokenizer_config.json tokenizer.json model.safetensors; do
  for i in $(seq 1 50); do
    curl -sSfL -C - --limit-rate ${RATE:-2M} -o "$DIR/$f" https://huggingface.co/$REPO/resolve/$REV/$f && break
    echo "$(date +%T) $f attempt $i failed, retrying in 60 s"; sleep 60
  done
  echo "$(date +%T) $f ok"
done
sha256sum -c <<EOF
b6d27c11283798debbfbcb1bd3bbdbcebac6c9b20d0be0c5b79231c97de97501  $DIR/tokenizer.json
af027b64e0f19530bbff7828e7062936d8aa39e06f22f37552e39911a064b768  $DIR/model.safetensors
EOF
echo "done: $DIR"
