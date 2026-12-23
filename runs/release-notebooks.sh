#!/bin/bash
# JupyterLab for the release notebooks (release/notebooks), localhost only (VS Code port forwarding or an SSH tunnel).
# Kernel: ~/.venvs/vllm plus peft (~/.venvs/picojev). Rows, merged models and scores go to runs/release_host/, whose
# adapters are links to runs/final/, so nothing in runs/final/ is changed.
#   setsid nohup bash runs/release-notebooks.sh > runs/release_host/jupyter.log 2>&1 &     the URL is in the log
cd "$(dirname "$0")/.."
export SCREENER_DATA=$PWD/runs/release_host/data SCREENER_RUNS=$PWD/runs/release_host/runs
exec ~/.venvs/picojev/bin/jupyter lab --no-browser --ip 127.0.0.1 --port 8890 --ServerApp.root_dir="$PWD/release" \
  --LabApp.default_url=/lab/tree/notebooks/3_evaluate.ipynb
