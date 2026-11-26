#!/bin/bash
# MedCPT Article Encoder embeddings of the full PubMed baseline 2026 (scripts/embed_pubmed_medcpt.py), one process
# per GPU, each taking every other baseline file. Resumable: re-running skips finished files.
# Output: data/processed/pubmed_medcpt/*.npz (fp16, ~64 GB; not committed). Expected ~2-3 h on 2 GPUs.
#   setsid nohup bash runs/embed-pubmed-medcpt.sh > runs/embed-pubmed-medcpt.log 2>&1 &
cd "$(dirname "$0")/.."
for g in 0 1; do
  CUDA_VISIBLE_DEVICES=$g .venv/bin/python -I scripts/embed_pubmed_medcpt.py --shard $g --nshards 2 --workers 6 \
    > runs/embed-pubmed-medcpt.gpu$g.log 2>&1 &
done
wait
echo "$(date +%T) both shards finished; files: $(ls data/processed/pubmed_medcpt/*.npz | grep -v tmp | wc -l) of $(ls data/raw/pubmed_baseline/*.xml.gz | wc -l)"
