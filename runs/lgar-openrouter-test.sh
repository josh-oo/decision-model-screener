#!/bin/bash
# LGAR LLM stage (Llama-3.3-70B via OpenRouter, CoreWeave fp16) on the 20 CLEF TAR 2019 Intervention test reviews.
# Resumable: every response is cached in results/lgar/<run>/<review>.jsonl (one line per record); rerun after a failure.
# Detached from the terminal:  setsid nohup bash runs/lgar-openrouter-test.sh > runs/lgar_openrouter/test.log 2>&1 &
cd "$(dirname "$0")/.."
.venv/bin/python scripts/lgar_openrouter.py --workers 16
