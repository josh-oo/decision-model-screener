"""Score the official CLEF TAR 2019 Task 2 participant runs on our 20 Intervention test reviews.

The run files are the organisers' copies (https://github.com/CLEF-TAR/tar, 2019-TAR/participant-runs/Runs.zip),
unpacked to data/raw/clef2019_runs/Runs/. Each file is a TREC run (review, Q0, pmid, rank, score, tag).

- Records: the 41,996 (review, pmid) pairs of our qrels. Runs that cover all 31 test reviews are filtered to the
  20 Intervention ones. Never drop records: a qrels record missing from a run is appended at the bottom (in PMID
  order) and counted; run lines not in the qrels are ignored and counted.
- Ranking: the run's own rank order (rank column, then score), so there are no ties.
- Metrics: `screening.metrics`, macro over reviews, CLEF TAR abstract-level and content-level labels.

Output: results/clef2019_runs/per_review.csv, summary.csv, coverage.csv.
"""
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
from screening import RESULTS, metrics, read_qrels  # noqa: E402

RUNS = ROOT / "data" / "raw" / "clef2019_runs" / "Runs"
OUT = RESULTS / "clef2019_runs"

# team -> (uses relevance judgements of the review while ranking?, description)
TEAMS = {
    "University of Sheffield": ("no", "BM25 (title + Boolean query terms); the non-baseline runs add terms from "
                                      "lexical statistics learned on the CLEF 2019 training reviews"),
    "University of Padua": ("yes", "continuous active learning on BM25 (p = % of pool used for interactive "
                                   "training, t = documents read per phase); baseline_bm25_* without feedback"),
    "University of Amsterdam": ("yes", "ranking with sampling-based recall estimation / thresholding"),
}


def read_run(path):
    df = pd.read_csv(path, sep=r"\s+", header=None, usecols=[0, 2, 3, 4],
                     names=["review", "pmid", "rank", "score"], dtype={"pmid": str, "review": str})
    return df


def main():
    qrels = read_qrels("abs").rename(columns={"label": "label_abs"}).merge(
        read_qrels("content").rename(columns={"label": "label_content"}), on=["review", "pmid"])
    qrels[["label_abs", "label_content"]] = (qrels[["label_abs", "label_content"]] > 0).astype(int)
    reviews = sorted(qrels.review.unique())
    assert len(reviews) == 20 and len(qrels) == 41996, (len(reviews), len(qrels))

    per_review, coverage = [], []
    for path in sorted(p for p in RUNS.rglob("*") if p.is_file() and p.suffix != ".txt" and p.name != ".DS_Store"):
        team = path.relative_to(RUNS).parts[0]
        run = path.name
        df = read_run(path)
        df = df[df.review.isin(reviews)]
        if df.empty:
            continue  # e.g. Sheffield's DTA / prognosis / qualitative files
        dup = int(df.duplicated(["review", "pmid"]).sum())
        df = df.sort_values(["review", "rank", "score"], ascending=[True, True, False]).drop_duplicates(
            ["review", "pmid"])
        merged = qrels.merge(df, on=["review", "pmid"], how="left")
        missing = int(merged["rank"].isna().sum())
        extra = len(df) - (len(merged) - missing)
        coverage.append({"team": team, "run": run, "reviews_in_run": df.review.nunique(),
                         "missing_from_run": missing, "extra_in_run": extra, "duplicates": dup})
        for review, g in merged.groupby("review"):
            g = g.assign(_missing=g["rank"].isna()).sort_values(["_missing", "rank", "pmid"])
            for label in ("label_abs", "label_content"):
                m = metrics(g[label])
                if m:
                    per_review.append({"team": team, "run": run, "review": review,
                                       "level": label.removeprefix("label_"), **m})

    OUT.mkdir(parents=True, exist_ok=True)
    per_review = pd.DataFrame(per_review)
    per_review.to_csv(OUT / "per_review.csv", index=False)
    pd.DataFrame(coverage).to_csv(OUT / "coverage.csv", index=False)

    cols = ["MAP", "TNR@95%", "R@10%", "R@20%", "WSS@95%", "WSS@100%"]
    summary = per_review.groupby(["team", "run", "level"])[cols].mean().mul(100).round(1)
    summary["reviews"] = per_review.groupby(["team", "run", "level"]).size()
    summary = summary.reset_index()
    summary.insert(2, "uses_labels", [("no" if run.startswith("baseline_bm25") else TEAMS[team][0])
                                      for team, run in zip(summary.team, summary.run)])
    summary.to_csv(OUT / "summary.csv", index=False)

    pd.set_option("display.width", 200, "display.max_rows", 200)
    print(pd.DataFrame(coverage).to_string(index=False))
    for level in ("abs", "content"):
        print(f"\n== {level}-level labels")
        print(summary[summary.level == level].drop(columns="level").sort_values("MAP", ascending=False)
              .to_string(index=False))


if __name__ == "__main__":
    main()
