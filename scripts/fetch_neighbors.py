"""PubMed similar articles (elink) for a PMID list, into the shared cache data/raw/pubmed_neighbors.jsonl, with the
code of scripts/cochrane_negatives.py (neighbors()) and the download throttled to at most RATE bytes/s over all
threads (user, 2026-11-26: never above 2 MB/s). For the stage-1 rebuild with the new review rules (paper/NOTES.md).
  .venv/bin/python scripts/fetch_neighbors.py PMIDS.json
"""
import json, sys, threading, time
from pathlib import Path

import requests

sys.path.insert(0, str(Path(__file__).resolve().parent))
import cochrane_negatives as N  # noqa: E402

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


N.requests.post = throttled_post
seeds = json.load(open(sys.argv[1]))
t = time.time()
have = N.neighbors(seeds)
print(f"done: {sum(p in have for p in seeds)}/{len(seeds)} seeds cached, {_state['bytes'] / 1e6:.1f} MB in "
      f"{time.time() - t:.0f} s ({_state['bytes'] / 1e6 / max(1, time.time() - t):.2f} MB/s)", flush=True)
