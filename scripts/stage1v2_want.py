"""PMIDs the v2 stage-1 build needs (for scripts/baseline_cache_fill.py): every included/excluded report with a PMID
of the reviews prepare_cochrane_data.py --v2 selects, plus the top-10 PubMed similar articles of every included report
(cochrane_negatives.py --rank 10). Run after scripts/fetch_neighbors.py.
  COCHRANE_DIR=... SCREENER_DATA=... .venv/bin/python scripts/stage1v2_want.py OUT.json"""
import json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import prepare_cochrane_data as p
import cochrane_negatives as N
held, stage2 = p.held_out_v2()
refs = p.references()
crit = [json.loads(l) for l in p.CRITERIA.open()]
pairs, inc = set(), set()
for r in crit:
    if p.quality_v2(r, held, stage2) or r["doi"] not in refs:
        continue
    ref = refs[r["doi"]]
    i = {x["pmid"] for s in ref.get("included", []) for x in s["reports"] if x["pmid"]}
    if not i:
        continue
    inc |= i
    pairs |= i | {x["pmid"] for s in ref.get("excluded", []) for x in s["reports"] if x["pmid"]}
nb = N.cached(N.NEIGHBORS)
cand = {q for s in inc for q in nb.get(s, {}).get("links", [])[:10]}
print(f"included {len(inc):,}, reports {len(pairs):,}, no neighbors cached {len(inc - set(nb)):,}, candidates {len(cand):,}")
json.dump(sorted(pairs | cand), open(sys.argv[1], "w"))
print(f"want {len(pairs | cand):,}")
