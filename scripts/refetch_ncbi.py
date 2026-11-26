"""Re-fetch PMIDs from NCBI efetch and append them to data/raw/pubmed.jsonl (later rows win in every reader of the
cache). Used for the baseline texts with double spaces, which NCBI returns collapsed (stage-1 v2, 2026-11-26).
  .venv/bin/python scripts/throttled.py scripts/refetch_ncbi.py PMIDS.json"""
import json, sys, time
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "release"))
from screener import pubmed  # noqa: E402

ids = json.load(open(sys.argv[1]))
got = {}
for i in range(0, len(ids), 200):
    r = requests.post("https://eutils.ncbi.nlm.nih.gov/entrez/eutils/efetch.fcgi",
                      data={"db": "pubmed", "id": ",".join(ids[i:i + 200]), "retmode": "xml"}, timeout=120)
    r.raise_for_status()
    got |= pubmed.parse(r.content)
    time.sleep(0.4)
with open(ROOT / "data/raw/pubmed.jsonl", "a") as f:
    for p in ids:
        if p in got:
            f.write(json.dumps(got[p]) + "\n")
print(f"{len(got)} of {len(ids)} re-fetched; still with double spaces: "
      f"{sum('  ' in v['title'] + v['abstract'] for v in got.values())}")
