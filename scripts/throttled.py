"""Run a script with every requests.post download throttled to at most RATE bytes/s in total (all threads), e.g. the
stage-1 pipeline, whose few remaining NCBI calls (records newer than the local baseline) must stay under the cap
(user, 2026-11-26: never above 2 MB/s).
  .venv/bin/python scripts/throttled.py scripts/cochrane_negatives.py --rank 10
"""
import runpy, sys, threading, time

import requests

RATE = 1.5e6
_post, _lock = requests.post, threading.Lock()
_state = {"bytes": 0, "t0": time.time()}


def throttled_post(*args, **kwargs):
    r = _post(*args, stream=True, **kwargs)
    buf = bytearray()
    for chunk in r.iter_content(65536):
        buf += chunk
        with _lock:
            _state["bytes"] += len(chunk)
            wait = _state["bytes"] / RATE - (time.time() - _state["t0"])
        if wait > 0:
            time.sleep(wait)
    r._content, r._content_consumed = bytes(buf), True
    return r


requests.post = throttled_post
script, sys.argv = sys.argv[1], sys.argv[1:]
sys.path.insert(0, str(__import__("pathlib").Path(script).resolve().parent))
try:
    runpy.run_path(script, run_name="__main__")
finally:
    dt = time.time() - _state["t0"]
    print(f"[throttled] downloaded {_state['bytes'] / 1e6:.1f} MB in {dt:.0f} s ({_state['bytes'] / 1e6 / max(dt, 1):.2f} MB/s)",
          file=sys.stderr, flush=True)
