"""Benchmark rows for screening the psychosis register search (FINDINGS 32; search of 2026-11-24,
scripts/gepa_pubmed_search.py) with the final models in vLLM (scripts/score_vllm.py, unchanged).

Candidates: the top 200,000 PubMed records of the dense search (query = "query", MedCPT Query Encoder;
data/processed/gepa_pubmed/query__top200000.jsonl, texts from the local baseline). Criteria: the frozen GEPA pilot
criteria (gepa/criteria/psychosis_gepa-pilot_0.8b-kd_sonnet-5.5.txt, stripped, as in the 2026-11-24 screen). Row
builder: release/screener/prompt.row, the same as the benchmark and dense-search rows. No record dropped (no abstract:
title only). Four splits of 50,000 records (psychosis_0..3), the size the scorer handled for the dense search.

Meta: label_abstract = label_final = 1 if the PMID is linked to a register study (data/processed/gepa_pubmed/
registry.jsonl), else -1 (not judged); in_register; cochrane_train = the PMID is a Cochrane stage-1 training record
(1 = positive, 0 = negative, -1 = not a training record; release/labels/cochrane_records.tsv); dense_rank.

  .venv/bin/python scripts/psychosis_rows.py      -> data/psychosis/rows/benchmark/psychosis_<i>.jsonl (+ .meta.jsonl)
"""
import json, sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "release"))
from screener.prompt import row  # noqa: E402

PROC = ROOT / "data/processed/gepa_pubmed"
CRITERIA = (ROOT / "gepa/criteria/psychosis_gepa-pilot_0.8b-kd_sonnet-5.5.txt").read_text().strip()
OUT = ROOT / "data/psychosis/rows/benchmark"
CHUNK = 50_000

reg = set()
for line in open(PROC / "registry.jsonl"):
    reg.update(map(str, json.loads(line)["pmids"]))
tr = pd.read_csv(ROOT / "release/labels/cochrane_records.tsv", sep="\t", dtype={"pmid": str})
train = tr.groupby("pmid").label.max().to_dict()   # positive in any training review wins

cands = [json.loads(line) for line in open(PROC / "query__top200000.jsonl")]
assert len(cands) == 200_000 and len({c["pmid"] for c in cands}) == 200_000
OUT.mkdir(parents=True, exist_ok=True)
for i in range(0, len(cands), CHUNK):
    name = f"psychosis_{i // CHUNK}"
    with open(OUT / f"{name}.jsonl", "w") as fr, open(OUT / f"{name}.meta.jsonl", "w") as fm:
        for c in cands[i:i + CHUNK]:
            p = str(c["pmid"])
            y = 1 if p in reg else -1
            fr.write(json.dumps(row("psychosis", f"pmid:{p}", "abstract", CRITERIA,
                                    {"title": c["title"], "abstract": c["abstract"]}, max(y, 0)),
                                ensure_ascii=False) + "\n")
            fm.write(json.dumps({"review_id": "psychosis", "record_id": f"pmid:{p}", "label_source": "abstract",
                                 "label_abstract": y, "label_final": y, "dense_rank": c["dense_rank"],
                                 "in_register": p in reg, "cochrane_train": int(train.get(p, -1))}) + "\n")
    print(name, flush=True)
n_title_only = sum(not c["abstract"] for c in cands)
print(f"200,000 rows, {n_title_only:,} title only, {sum(str(c['pmid']) in reg for c in cands):,} in the register")
