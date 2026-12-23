#!/bin/bash
# Titles/abstracts (NCBI E-utilities) of every record of the 11 other CLEF TAR 2019 test reviews (DTA, qualitative,
# prognosis; paper/NOTES.md "Data"), into the release PubMed cache data/release/raw/pubmed.jsonl (append-only), via the
# same data.clef2019("test_other") call as release/notebooks/1_data. About 38k PMIDs. Started by day with the user's
# OK (2026-11-25), so the download is capped at RATE bytes/s (README "Large downloads"): each response is read in
# chunks and the reader sleeps whenever it is ahead of the cap. Resumable: cached PMIDs are not fetched again.
#   bash runs/fetch-clef2019-other-texts.sh            log: runs/fetch-clef2019-other-texts.log
set -euo pipefail
cd "$(dirname "$0")/.."
export SCREENER_DATA=$PWD/data/release RATE=${RATE:-2000000}
cd release
../.venv/bin/python - <<'E' 2>&1 | tee ../runs/fetch-clef2019-other-texts.log
import os, sys, time
import requests
sys.path.insert(0, ".")
from screener import data, pubmed

RATE, total, t0 = int(os.environ["RATE"]), [0], time.time()
_post = requests.post

def capped_post(*args, **kwargs):
    r = _post(*args, stream=True, **kwargs)
    chunks = []
    for chunk in r.iter_content(64 * 1024):
        chunks.append(chunk)
        total[0] += len(chunk)
        ahead = total[0] / RATE - (time.time() - t0)
        if ahead > 0:
            time.sleep(ahead)
    r._content = b"".join(chunks)
    return r

pubmed.requests.post = capped_post
records = [r for r in data.clef2019("test")[1] if r["review_id"] not in data.TEST["Intervention"]]
reviews = {r["review_id"] for r in records}
text = pubmed.fetch(sorted({r["pmid"] for r in records}))   # clef2019 already fetched; this only counts
pmids = {r["pmid"] for r in records}
empty = sum(1 for p in pmids if not text[p]["title"])
no_abs = sum(1 for p in pmids if not text[p]["abstract"])
print(f"{len(reviews)} reviews, {len(records)} records, {len(pmids)} PMIDs; {empty} without title, {no_abs} without "
      f"abstract; downloaded {total[0] / 1e6:.0f} MB in {time.time() - t0:.0f} s")
E
