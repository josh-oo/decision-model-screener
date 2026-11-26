#!/bin/bash
# LGAR stage 2: monoT5-3B scores for all 41,996 test records (query = review title). Resumable (cache per review).
#   GPU=0 RATE=2M setsid nohup bash runs/lgar-monot5.sh > runs/lgar_openrouter/monot5.log 2>&1 &
# Download with curl at a capped rate (the institute's connection is fragile; AGENTS.md: large downloads at night),
# resumable (-C -), checked against the LFS sha256, into data/models/ (not committed).
cd "$(dirname "$0")/.."
REPO=castorini/monot5-3b-msmarco-10k
REV=bc0c419a438c81f592f878ce32430a1823f5db6c
SHA=305d32a3263382d4f8656199d0ff91fca91f9cba73f09d473ad4e585379f0597
DIR=data/models/monot5-3b-msmarco-10k
mkdir -p $DIR
for f in config.json special_tokens_map.json spiece.model tokenizer_config.json pytorch_model.bin; do
  for i in $(seq 1 50); do
    curl -sSfL -C - --limit-rate ${RATE:-2M} -o $DIR/$f https://huggingface.co/$REPO/resolve/$REV/$f && break
    echo "$(date +%T) $f attempt $i failed, retrying in 60 s"; sleep 60
  done
done
echo "$SHA  $DIR/pytorch_model.bin" | sha256sum -c || { echo "checksum mismatch"; exit 1; }
CUDA_VISIBLE_DEVICES=${GPU:-0} MONOT5_PATH=$DIR .venv/bin/python scripts/lgar_rerank.py --batch-size ${BS:-16}
