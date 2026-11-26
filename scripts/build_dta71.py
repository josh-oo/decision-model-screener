"""Stage-2 rows from the DTA part of the official CLEF TAR 2019 development set (rule 2, decision 2026-11-26), for the
1:1 vs 1:3 check (runs/dta71-ratio.sh). Development data: written to data/dev/dta71/rows/, not to the release rows.

Same as release/screener/data.py dta_rows() except:
  - topics: all 72 DTA development topics (2018 Task 2 Training + Testing topic files; their 2018 "full" qrels are
    identical to the 2019 development qrels, checked 2026-11-26) minus every 2019 val/test review (CD011686);
  - criteria: data/processed/cochrane_criteria.jsonl, overridden by data/processed/cochrane_criteria_dta_extra.jsonl
    (the 11 topics fetched on 2026-11-26, 5 of them with the full criteria from PMC); tables removed (CLEF format);
  - nested ratios: per topic the excludes are one fixed random order (seed 0); after the leakage guard (PMID before the
    fetch, title after) and dropping records without abstract, 1:3 takes the first 3 valid excludes per valid include
    and 1:1 the first 1, so the 1:1 rows are a subset of the 1:3 rows (exact ratios; the release sampled 3 per include
    before dropping records without abstract, giving 2.84).
PubMed: only PMIDs missing from data/raw/pubmed.jsonl are fetched (release pubmed.fetch, shared cache), streamed and
throttled to at most 1.5 MB/s (user: never above 2 MB/s).
  SCREENER_DATA=$PWD/data/release .venv/bin/python scripts/build_dta71.py
"""
import json, math, os, random, sys, time
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "release"))
import requests  # noqa: E402
from screener import data, pubmed  # noqa: E402

RATE = 1.5e6  # bytes per second
OUT = ROOT / "data/dev/dta71"
_post = requests.post


def throttled_post(*args, **kwargs):
    r = _post(*args, stream=True, **kwargs)
    buf, t0 = bytearray(), time.time()
    for chunk in r.iter_content(65536):
        buf += chunk
        wait = len(buf) / RATE - (time.time() - t0)
        if wait > 0:
            time.sleep(wait)
    r._content, r._content_consumed = bytes(buf), True
    return r


pubmed.requests.post = throttled_post

# held-out papers (all 49 val/test reviews, any label): same keys as release/notebooks/1_data.ipynb
held = data.held_out_records()
held_reviews = {rid for split in held.values() for rid in split[0]}
held_keys = set().union(*(data.paper_keys(r) for split in held.values() for r in split[1]))
print(f"held out: {len(held_reviews)} reviews, {len(held_keys):,} paper keys", flush=True)

task2 = data.clef_repo() / "2018-TAR" / "Task2"
topics = sorted(set(os.listdir(task2 / "Training" / "topics")) | set(os.listdir(task2 / "Testing" / "topics")))
dupes = sorted(set(topics) & held_reviews)
topics = [t for t in topics if t not in held_reviews]
criteria = {}
for f in ("cochrane_criteria.jsonl", "cochrane_criteria_dta_extra.jsonl"):
    for r in data.read(ROOT / "data/processed" / f):
        if r.get("criteria"):
            criteria[r["review"]] = r["criteria"]
missing = [t for t in topics if t not in criteria]
assert not missing, f"topics without criteria: {missing}"
labels = defaultdict(dict)
for part, name in (("Training", "full.train.abs.2018.qrels"), ("Testing", "full.test.abs.2018.qrels")):
    for (t, p), y in data.qrels(task2 / part / "qrels" / name).items():
        labels[t][p] = int(y)
print(f"topics: {len(topics)} (left out as val/test reviews: {dupes})", flush=True)

rng = random.Random(0)
pos, order, n_pmid = {}, {}, 0
for t in topics:
    clean = {p: y for p, y in labels[t].items() if "pmid:" + p not in held_keys}
    n_pmid += len(labels[t]) - len(clean)
    pos[t] = sorted(p for p, y in clean.items() if y)
    neg = sorted(p for p, y in clean.items() if not y)
    order[t] = rng.sample(neg, len(neg))


def valid(p, text):
    rec = text.get(p) or {}
    return rec.get("abstract", "").strip() and not data.paper_keys(rec) & held_keys


take = {t: math.ceil(4 * len(pos[t])) for t in topics}  # 4 per include fetched first, more if too few are valid
while True:
    want = sorted({p for t in topics for p in pos[t] + order[t][:take[t]]})
    text = pubmed.fetch(want)
    short = []
    for t in topics:
        vp = [p for p in pos[t] if valid(p, text)]
        vn = [p for p in order[t][:take[t]] if valid(p, text)]
        if len(vn) < 3 * len(vp) and take[t] < len(order[t]):
            short.append(t)
            take[t] = min(len(order[t]), take[t] + 2 * len(pos[t]) + 20)
    if not short:
        break
    print(f"more excludes needed for {len(short)} topics", flush=True)

n_title = sum(bool(data.paper_keys(text.get(p) or {}) & held_keys) for t in topics for p in pos[t] + order[t][:take[t]])
print(f"leakage guard: {n_pmid:,} pool records left out by PMID, {n_title} fetched records by title", flush=True)
stats = {}
for ratio in (1, 3):
    picked = []
    for t in topics:
        vp = [p for p in pos[t] if valid(p, text)]
        vn = [p for p in order[t][:take[t]] if valid(p, text)][:ratio * len(vp)]
        picked += [(t, p, 1) for p in vp] + [(t, p, 0) for p in vn]
    random.Random(0).shuffle(picked)
    rows = [data.row(t, f"pmid:{p}", "clefdta2019dev", data.dta_criteria(criteria[t]), text[p], y) for t, p, y in picked]
    meta = [dict(review_id=t, record_id=f"pmid:{p}", label_source="abstract") for t, p, _ in picked]
    data.DATA = OUT
    data.write(f"dta71_1to{ratio}", "train", rows, meta)
    stats[f"1to{ratio}"] = dict(rows=len(rows), includes=sum(y for *_, y in picked), topics=len({t for t, *_ in picked}))
one = {json.loads(l)["id"] for l in open(OUT / "rows/dta71_1to1/train.jsonl")}
three = {json.loads(l)["id"] for l in open(OUT / "rows/dta71_1to3/train.jsonl")}
assert one <= three, "1:1 rows must be a subset of the 1:3 rows"
bench = OUT / "rows/benchmark"
if not bench.exists():
    bench.symlink_to(ROOT / "data/release/rows/benchmark")
json.dump(dict(topics=topics, left_out=dupes, pool_left_out_by_pmid=n_pmid, fetched_left_out_by_title=n_title, **stats),
          open(OUT / "build.json", "w"), indent=1)
print(json.dumps(stats), flush=True)
