"""Per-review metrics of the five baselines of Table tab:main (Jev, LGAR, monoT5-3B, MedCPT, BM25) on the 31 test reviews,
from their cached scores (nothing is scored), with the metric code and the tie rule of our models
(release/screener/metrics.py: records with the same score, lower PMID first).
Until 2026-12-23 MedCPT, monoT5 and BM25 broke ties by BM25 score, a rule of the first Jev experiments (src/screening.py).
LGAR: LLM grade, then monoT5 within a grade (the LGAR method), then PMID.

  .venv/bin/python scripts/baseline_per_review.py   -> results/test_all/baselines_per_review.csv
"""
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "release"), str(ROOT / "src")]
import screening  # noqa: E402
from screener.metrics import per_review  # noqa: E402

LGAR = ROOT / "results/lgar/llama-3.3-70b__coreweave-fp16__scale0-19__rq"
read = lambda *files: pd.concat(pd.read_csv(f, dtype={"pmid": str}) for f in files)
med = read(*(ROOT / f"results/medcpt/{s}_scores.csv" for s in ("test", "test_other")))
lgar = read(LGAR / "final_ranking.csv", LGAR / "final_ranking_test_other.csv")
bm25 = screening.add_bm25(*screening.load_records())[["review", "pmid", "bm25"]]   # the 20 intervention reviews
bm25 = pd.concat([bm25.assign(pmid=bm25.pmid.astype(str)), med.dropna(subset="bm25")[["review", "pmid", "bm25"]]])
order = lgar[["llm_score", "monot5"]].apply(tuple, axis=1)
lgar["lgar"] = order.map({x: i for i, x in enumerate(sorted(set(order)))})   # equal grade and monoT5 score: a tie
labels = med[["review", "pmid", "label_abs", "label_content"]]


def frame(df, col):
    df = df[["review", "pmid", col]].merge(labels, on=["review", "pmid"], validate="1:1")
    return pd.DataFrame({"review_id": df.review, "record_id": "pmid:" + df.pmid, "p": df[col],
                         "label_abstract": df.label_abs, "label_final": df.label_content.fillna(0)})


systems = {"Jev (API)": read(*(ROOT / f"results/jev_release/{s}/scores.csv" for s in ("test", "test_other"))),
           "LGAR (API)": frame(lgar, "lgar"), "monoT5-3B": frame(lgar, "monot5"),
           "MedCPT bi-encoder": frame(med, "bi"), "BM25": frame(bm25, "bm25")}
out = []
for name, scores in systems.items():
    assert len(scores) == 82_421 and scores.p.notna().all(), name
    out.append(per_review(scores.fillna({"label_final": 0})).assign(system=name))
out = pd.concat(out)
out.to_csv(ROOT / "results/test_all/baselines_per_review.csv", index=False)
print(out.pivot_table(index="system", columns=["level", "metric"], values="value").round(1).to_string())
