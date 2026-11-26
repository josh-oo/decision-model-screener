#!/bin/bash
# Large downloads for the next runs, only at night (AGENTS.md): waits until 23:00 server time, then
#   1. OmniJev/OneJev-9B at da3299f (~19 GB) into the HF cache: base of the new 9B teacher (runs/release-9b-teacher.sh)
#   2. the vLLM 0.34.0 environment ~/.venvs/vllm (INFERENCE.md) for release/notebooks/5_serve_vllm.ipynb
# Plain HTTP (resumable) instead of Xet; retried until complete. Log: runs/release-night-downloads.log
#   nohup bash runs/release-night-downloads.sh > /dev/null 2>&1 &
set -u
cd "$(dirname "$0")/.."
LOG=runs/release-night-downloads.log
log() { echo "$(date '+%F %T') $*" >> $LOG; }
log "waiting for 23:00"
while [ "$(date +%H)" -lt 23 ] && [ "$(date +%H)" -ge 5 ]; do sleep 60; done
log "start"
set -a; . ./.env; set +a
for i in 1 2 3 4 5 6; do
  HF_HUB_DISABLE_XET=1 .venv/bin/hf download OmniJev/OneJev-9B --revision da3299f5c93868150ef4aecaf278098f0c3bd448 \
    >> $LOG 2>&1 && { log "OneJev-9B done"; break; }
  log "OneJev-9B attempt $i failed"; sleep 120
done
[ -x ~/.venvs/vllm/bin/python ] || python3.12 -m venv ~/.venvs/vllm
~/.venvs/vllm/bin/pip install -q vllm==0.34.0 pandas scipy ipykernel >> $LOG 2>&1 \
  && ~/.venvs/vllm/bin/python -m ipykernel install --user --name vllm --display-name "vLLM 0.34" >> $LOG 2>&1 \
  && log "vLLM env done" || log "vLLM env FAILED"
[ "$(date +%H)" -lt 5 ] || [ "$(date +%H)" -ge 23 ] || log "WARNING: finished after 05:00"
log "all done"
