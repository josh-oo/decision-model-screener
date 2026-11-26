#!/bin/bash
# Stage-2 rows at the natural include share (development, 2026-11-25; user): every candidate of the CLEF TAR 2018
# Task 2 training topics instead of 3 sampled excludes per include. One factor vs data/release/rows/dta (3:1): the
# number of excludes. Same release code (data.dta_rows, neg_ratio large enough to keep all), same leakage guard, same
# rule for records without abstract (left out of training, as in the 3:1 set), same seed. Stage 1 is unchanged.
# Text: the 3:1 build's PubMed cache plus the local 2026 baseline (scripts/pubmed_baseline_extract.py, same parse as
# release/screener/pubmed.py); E-utilities only for PMIDs not in the baseline. Texts of PMIDs already cached are
# compared with the baseline extract and the share that differs is logged.
#   setsid nohup bash runs/dta-natural-rows.sh > runs/dta-natural-rows.log 2>&1 &
set -euo pipefail
cd "$(dirname "$0")/.."
ROOT=$PWD
D=$ROOT/data/dev/natural            # SCREENER_DATA for this build
mkdir -p $D/raw
for f in clef_tar cochrane cochrane_criteria.jsonl; do ln -sfn $ROOT/data/release/raw/$f $D/raw/$f; done
[ -f $D/raw/pubmed.jsonl ] || cp $ROOT/data/release/raw/pubmed.jsonl $D/raw/pubmed.jsonl

echo "$(date '+%F %T') PMID list"
.venv/bin/python - "$D" <<'PY'
import json, sys
from pathlib import Path
D = Path(sys.argv[1])
crit = {json.loads(l)["review"] for l in open(D / "raw/cochrane_criteria.jsonl") if json.loads(l).get("criteria")}
q = D / "raw/clef_tar/2018-TAR/Task2/Training/qrels/full.train.abs.2018.qrels"
pm = sorted({l.split()[2] for l in open(q) if l.split()[0] in crit})
(D / "dta_pmids.txt").write_text("\n".join(pm) + "\n")
print(len(pm), "PMIDs")
PY

echo "$(date '+%F %T') baseline extract"
[ -f $D/baseline_extract.jsonl ] || .venv/bin/python scripts/pubmed_baseline_extract.py $D/dta_pmids.txt \
  $D/baseline_extract.jsonl --workers 32

echo "$(date '+%F %T') merge into cache (cached entries kept as they are)"
.venv/bin/python - "$D" <<'PY'
import json, sys
from pathlib import Path
D = Path(sys.argv[1])
cache = {}
for l in open(D / "raw/pubmed.jsonl"):
    r = json.loads(l); cache[r["pmid"]] = r
same = diff = new = 0
with open(D / "raw/pubmed.jsonl", "a") as f:
    for l in open(D / "baseline_extract.jsonl"):
        r = json.loads(l)
        c = cache.get(r["pmid"])
        if c is None:
            f.write(json.dumps(r) + "\n"); new += 1
        elif (c["title"], c["abstract"]) == (r["title"], r["abstract"]):
            same += 1
        else:
            diff += 1
print(f"baseline vs cached E-utilities text: {same:,} identical, {diff:,} differ; {new:,} new PMIDs added")
PY

echo "$(date '+%F %T') rows"
cd release/notebooks
SCREENER_DATA=$D $ROOT/.venv/bin/python - <<'PY'
import sys
sys.path.insert(0, "..")
from screener import DATA, data
held = data.held_out_records()
held_out = [r for _, records in held.values() for r in records]
held_out_keys = set().union(*map(data.paper_keys, held_out))
held_reviews = {r["review_id"] for r in held_out}
cochrane_reviews = {r["review_id"] for r in data.read(DATA / "raw" / "cochrane" / "reviews.jsonl")}
rows, meta = data.dta_rows(DATA / "raw" / "cochrane_criteria.jsonl", held_out_keys, neg_ratio=1e9)
assert not {m["review_id"] for m in meta} & (cochrane_reviews | held_reviews)
assert not {m["record_id"] for m in meta} & {"pmid:" + r["pmid"] for r in held_out}, "a stage-2 row is a held-out paper"
data.write("dta_natural", "train", rows, meta)
PY
cd $ROOT
echo "$(date '+%F %T') nested check against the 3:1 set"
.venv/bin/python - <<'PY'
import json
ids = lambda p: {json.loads(l)["id"] for l in open(p)}
a, b = ids("data/release/rows/dta/train.jsonl"), ids("data/dev/natural/rows/dta_natural/train.jsonl")
print(f"3:1 rows {len(a):,}, natural rows {len(b):,}, 3:1 rows missing from natural: {len(a - b)}")
PY
echo "$(date '+%F %T') done"
