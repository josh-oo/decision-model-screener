"""Zero-shot MedCPT (cross-encoder and bi-encoder, review title as query) on the other 11 CLEF TAR 2019 Task 2 test
reviews (DTA 8, qualitative 2, prognosis 1; release split test_other), as scripts/medcpt_rerank.py does for val and the
Intervention test reviews (same models, pinned revisions, same scoring functions).

- Records and labels: release/screener/data.clef2019("test") without Intervention (every pair of the official qrels, PubMed text from
  the cache; missing abstract: scored on the title). The same 40,425 pairs as benchmark/test_other.
- Query: the review title from the official CLEF TAR 2019 topic file (Task2/Testing/<type>/topics/<id>, "Title:");
  LGAR's info.json titles are used for the Intervention test reviews, but LGAR has no files for these 11.
- Ties: BM25 (query = review title), then PMID.

Output: results/medcpt/test_other_scores.csv, per_review_test_other.csv (S.metrics per review and label level).
    CUDA_VISIBLE_DEVICES=1 SCREENER_DATA=$PWD/data/release .venv/bin/python scripts/medcpt_test_other.py
"""
import re, sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "release"))
import medcpt_rerank as M  # noqa: E402
from screener import data  # noqa: E402

S = M.S
TOPICS = ROOT / "data/raw/clef_tar_repo/2019-TAR/Task2/Testing"

recs = [r for r in data.clef2019("test")[1] if r["review_id"] not in data.TEST["Intervention"]]
records = pd.DataFrame(recs).rename(columns={"review_id": "review", "label_abstract": "label_abs",
                                             "label_final": "label_content"})
records["title"], records["abstract"] = records.title.fillna(""), records.abstract.fillna("")
titles = {}
for f in TOPICS.glob("*/topics/CD*"):
    titles[f.name] = re.search(r"^Title:\s*(.+?)\s*$", f.read_text(), re.M).group(1)
assert set(records.review) <= set(titles), set(records.review) - set(titles)
titles = {r: titles[r] for r in records.review.unique()}

from rank_bm25 import BM25Okapi  # noqa: E402
records["bm25"] = 0.0
for review, df in records.groupby("review"):
    bm = BM25Okapi([S.tokens(t + " " + a) or ["_"] for t, a in zip(df.title, df.abstract)])
    records.loc[df.index, "bm25"] = bm.get_scores(S.tokens(titles[review]))
records["cross"] = M.cross_scores(records, titles)
records["bi"] = M.bi_scores(records, titles)
records[["review", "pmid", "cross", "bi", "bm25", "label_abs", "label_content"]].to_csv(
    M.OUT / "test_other_scores.csv", index=False)

per = []
for name, col in (("MedCPT cross-encoder (title)", "cross"), ("MedCPT bi-encoder (title)", "bi"), ("BM25 (title)", "bm25")):
    for review, g in records.groupby("review"):
        ranked = g.sort_values([col, "bm25", "pmid"], ascending=[False, False, True])
        for label in ("label_abs", "label_content"):
            m = S.metrics(ranked[label])
            if m:
                per.append({"split": "test_other", "system": name, "review": review,
                            "level": label.removeprefix("label_"), **m})
per = pd.DataFrame(per)
per.to_csv(M.OUT / "per_review_test_other.csv", index=False)
print(f"{records.review.nunique()} reviews, {len(records)} records, {int((records.abstract == '').sum())} title only")
print(per.groupby(["system", "level"])[["MAP", "WSS@95%", "TNR@95%", "R@10%"]].mean().mul(100).round(1).to_string())
