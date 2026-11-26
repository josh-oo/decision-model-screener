#!/bin/bash
# Lane 0 of runs/pyramid-queue.sh, started only after runs/download-onejev9b.sh has finished (9B weights complete).
cd "$(dirname "$0")/.."
while pgrep -f download-onejev9b.sh >/dev/null; do sleep 60; done
exec bash runs/pyramid-queue.sh 0
