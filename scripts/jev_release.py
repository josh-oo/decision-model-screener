"""Zero-shot Jev on the release request of our final models, one record per call (user, 2026-11-28).

Request = data/release/rows/benchmark/<split>.jsonl exactly as the models get it (state = the review's selection
criteria, question = the `include` question with the record); the target (label) is dropped and the pinned model added.
Jev is not deterministic (FINDINGS entry 39), so this is one run; scored once per split.

  python scripts/jev_release.py --split test                    # every review; finished records are not called again
  python scripts/jev_release.py --split test --report           # metrics from the cache only

Cache: results/jev_release/<split>/typesafe_jev-1.14/<review>.jsonl (raw responses). For CD011977 (test) the
one-record-per-call run of entry 39 (results/jev_batch_check/CD011977/single_a.jsonl, the same request) is reused.
Scores: results/jev_release/<split>/scores.csv; per review: per_review.csv. A failed call gets the lowest score and is
counted, never dropped. Metrics: release/screener/metrics.py (the scorer of our models; ties by record id).
"""
import argparse, json, sys
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

import pandas as pd
from tqdm.auto import tqdm

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "release"))
import screening as S  # noqa: E402
from screener import metrics  # noqa: E402

ROWS = ROOT / "data" / "release" / "rows" / "benchmark"


def body(row):
    return {"model": S.MODEL, "state": row["state"], "questions": {"include": row["question"]}}


def seed_from_check(out):
    """Reuse entry 39's single-record run of CD011977 (identical requests) instead of calling again."""
    src = ROOT / "results" / "jev_batch_check" / "CD011977" / "single_a.jsonl"
    dst = out / "CD011977.jsonl"
    if src.exists() and not dst.exists():
        with dst.open("w") as f:
            for r in map(json.loads, src.open()):
                f.write(json.dumps({"record_id": r["record_ids"][0], "response": r["response"]}) + "\n")


def run_review(review, items, out, workers):
    path = out / f"{review}.jsonl"
    done = set()
    if path.exists():
        done = {r["record_id"] for r in map(json.loads, path.open()) if "error" not in r["response"]}
    todo = [(rid, b) for rid, b in items if rid not in done]
    if not todo:
        return
    with ThreadPoolExecutor(workers) as pool, path.open("a") as f:
        futures = {pool.submit(S.call, b): rid for rid, b in todo}
        for fut in tqdm(as_completed(futures), total=len(futures), desc=review, leave=False):
            resp = fut.result()
            if resp.get("error", "").startswith(("401", "402", "403")):
                pool.shutdown(cancel_futures=True)
                raise RuntimeError(resp["error"])
            f.write(json.dumps({"record_id": futures[fut], "response": resp}) + "\n")
            f.flush()


def report(meta, out, split):
    p, cost, versions = {}, 0.0, set()
    for path in out.glob("*.jsonl"):
        for r in map(json.loads, path.open()):
            score = r["response"].get("answers", {}).get("include", {}).get("noul")
            if score is not None:
                p[path.stem, r["record_id"]] = score
                versions.add(r["response"]["model"])
            cost += r["response"].get("usage", {}).get("cost") or 0
    df = pd.DataFrame([{**m, "p": p.get((m["review_id"], m["record_id"]))} for m in meta])
    missing = int(df.p.isna().sum())
    df["p"] = df.p.fillna(-1.0)
    print(f"{split}: scored {len(df) - missing} of {len(df)} records in {df.review_id.nunique()} reviews | "
          f"failed (ranked last): {missing} | model: {sorted(versions)} | cost: ${cost:.2f}")
    df["label_final"] = df.label_final.fillna(0)
    df[["review_id", "record_id", "p", "label_abstract", "label_final"]].to_csv(out.parent / "scores.csv", index=False)
    per = metrics.per_review(df)
    per.to_csv(out.parent / "per_review.csv", index=False)
    print(per.pivot_table(index="level", columns="metric", values="value").round(1).to_string())
    print("reviews per level:", per.groupby("level").review_id.nunique().to_dict())


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--split", default="test")
    ap.add_argument("--reviews", default=None, help="comma list; default: every review of the split")
    ap.add_argument("--workers", type=int, default=8)
    ap.add_argument("--report", action="store_true")
    args = ap.parse_args()
    rows = [json.loads(l) for l in (ROWS / f"{args.split}.jsonl").open()]
    meta = [json.loads(l) for l in (ROWS / f"{args.split}.meta.jsonl").open()]
    assert [r["id"] for r in rows] == [f"{m['review_id']}|{m['record_id']}" for m in meta]
    out = ROOT / "results" / "jev_release" / args.split / "typesafe_jev-1.14"
    out.mkdir(parents=True, exist_ok=True)
    if args.split == "test":
        seed_from_check(out)
    if not args.report:
        by_review = {}
        for r, m in zip(rows, meta):
            by_review.setdefault(m["review_id"], []).append((m["record_id"], body(r)))
        reviews = args.reviews.split(",") if args.reviews else sorted(by_review, key=lambda k: len(by_review[k]))
        for review in tqdm(reviews, desc="reviews"):
            run_review(review, by_review[review], out, args.workers)
    report(meta, out, args.split)


if __name__ == "__main__":
    main()
