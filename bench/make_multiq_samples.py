"""Throughput sample for several articles per request with the Clef joint-schema model: the review is the state and each
article is one question (speed test only; no model was trained this way, so its scores mean nothing).

  .venv/bin/python bench/make_multiq_samples.py

From the 4,555 records with an abstract of sample5000.jsonl, grouped by review in sample order and cut into chunks of
k = 1, 4, 8, 16 articles (the last chunk of a review may be shorter). Writes data/processed/bench/tok_multiq_k{k}.jsonl:
ids, joint schema spans (counted from the end), n_articles.
"""
import json
from collections import defaultdict
from pathlib import Path

from transformers import AutoTokenizer
from unsloth._vendor.clef.joint_schema_model import render
from unsloth.models.clef import encode_record
from unsloth.models.decision import _clef_question

OUT = Path(__file__).resolve().parent.parent / "data/processed/bench"
tok = AutoTokenizer.from_pretrained("unsloth/Qwen3.5-0.8B", revision="23c69c53358a07516b5827588b3fdb12ae78fd65")
sample = [json.loads(l) for l in open(OUT / "sample5000.jsonl")]
by_review = defaultdict(list)
for r in sample:
    if r["state"]["record"].get("abstract"):
        by_review[r["meta"]["review_id"]].append(r)

for k in (1, 4, 8, 16):
    n = 0
    with open(OUT / f"tok_multiq_k{k}.jsonl", "w") as f:
        for rid, recs in by_review.items():
            for i in range(0, len(recs), k):
                chunk = recs[i:i + k]
                q = {f"article_{j}": _clef_question({"type": "noul", "instructions": "Should this article be included "
                     "in the systematic review (meets all inclusion criteria, none of the exclusion criteria)?\n"
                     + render(r["state"]["record"])}) for j, r in enumerate(chunk)}
                e = encode_record(tok, {"state": render(chunk[0]["state"]["review"]), "questions": q}, max_length=32768)
                L = len(e.input_ids)
                schema = {"question_types": [x.question_type for x in e.questions],
                          "question_spans": [[x.question_span[0] - L, x.question_span[1] - L] for x in e.questions],
                          "option_spans": [[s - L, t - L] for x in e.questions for s, t in x.option_spans],
                          "option_counts": [len(x.option_spans) for x in e.questions]}
                f.write(json.dumps({"review_id": rid, "n_articles": len(chunk), "ids": list(e.input_ids), "schema": schema}) + "\n")
                n += len(chunk)
    print("k", k, "articles", n)
