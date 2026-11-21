#!/usr/bin/env bash
# Self-hosted Trackio dashboard + log server for this project (see TRAINING_NOTES.md, "Tracking").
# Runs as the systemd user service `trackio`; can also be started by hand.
# Data: runs/trackio/ (SQLite). Bound to localhost only: open it through an SSH tunnel.
set -euo pipefail
cd "$(dirname "$0")/.."
# Fixed write token from .env, so clients keep working across restarts. Only this key is read.
TRACKIO_WRITE_TOKEN=$(grep '^TRACKIO_WRITE_TOKEN=' .env | cut -d= -f2-)
export TRACKIO_WRITE_TOKEN
export TRACKIO_DIR="$PWD/runs/trackio"
export GRADIO_SERVER_PORT="${TRACKIO_PORT:-7860}"
mkdir -p "$TRACKIO_DIR"
exec .venv/bin/trackio show --host 127.0.0.1 --no-footer
