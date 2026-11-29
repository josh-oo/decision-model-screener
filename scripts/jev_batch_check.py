"""Does Jev score a record the same whether it is asked alone or with other records in one call?

Several records as separate questions in one call share the state (the review's criteria), which is billed once per
call, so batching would cut the cost of a Jev run by about 65% at 8 records per call. This checks on one test review
whether it changes the scores (user, 2026-11-28). Request = the release request of our final models
(data/release/rows/benchmark/test.jsonl: criteria as state, record in the question); labels are never sent.

Runs (each cached in results/jev_batch_check/<review>/<run>.jsonl, raw responses):
  single_a, single_b   one record per call, question name "include" (exactly the models' request), twice: noise floor
  batch8_order         8 records per call in file order, question names q0..q7
  batch8_shuffled      8 records per call after a seeded shuffle: other neighbours and positions
single_a is the release request at one record per call, so it is reused for this review in the full test run.

  python scripts/jev_batch_check.py --review CD011977
"""
import argparse, json, random, sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd


ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
import screening as S  # noqa: E402

ROWS = ROOT / "data" / "release" / "rows" / "benchmark" / "test.jsonl"


def run(name, calls, out, workers=8):
    """calls: list of (record_ids, body). Cached: a run is only called for records without an answer."""
    path = out / f"{name}.jsonl"
    done = set()
    if path.exists():
        for r in map(json.loads, path.open()):
            if "error" not in r["response"]:
                done.update(r["record_ids"])
    todo = [c for c in calls if not set(c[0]) <= done]
    with ThreadPoolExecutor(workers) as pool, path.open("a") as f:
        for (ids, _), resp in zip(todo, pool.map(lambda c: S.call(c[1]), todo)):
            f.write(json.dumps({"record_ids": ids, "response": resp}) + "\n")
    scores, cost, failed, models = {}, 0.0, 0, set()
    for r in map(json.loads, path.open()):
        resp = r["response"]
        if "error" in resp:
            failed += 1
            continue
        models.add(resp["model"])
        cost += resp["usage"]["cost"]
        answers = resp["answers"]
        names = ["include"] if len(r["record_ids"]) == 1 else [f"q{i}" for i in range(len(r["record_ids"]))]
        for rid, q in zip(r["record_ids"], names):
            scores[rid] = answers[q]["noul"]
    return pd.Series(scores, name=name), cost, failed, models


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--review", default="CD011977")
    ap.add_argument("--k", type=int, default=8)
    args = ap.parse_args()
    rows = [r for r in map(json.loads, ROWS.open()) if r["id"].split("|")[0] == args.review]
    state = rows[0]["state"]
    assert all(r["state"] == state for r in rows)
    ids = [r["id"].split("|")[1] for r in rows]
    question = {r["id"].split("|")[1]: r["question"] for r in rows}
    out = ROOT / "results" / "jev_batch_check" / args.review
    out.mkdir(parents=True, exist_ok=True)

    def single(rid):
        return [rid], {"model": S.MODEL, "state": state, "questions": {"include": question[rid]}}

    def batches(order):
        return [(chunk, {"model": S.MODEL, "state": state,
                         "questions": {f"q{i}": question[rid] for i, rid in enumerate(chunk)}})
                for chunk in (order[i:i + args.k] for i in range(0, len(order), args.k))]

    shuffled = ids[:]
    random.Random(0).shuffle(shuffled)
    plan = {"single_a": [single(r) for r in ids], "single_b": [single(r) for r in ids],
            "batch8_order": batches(ids), "batch8_shuffled": batches(shuffled)}
    res = {name: run(name, calls, out) for name, calls in plan.items()}
    df = pd.concat([s for s, *_ in res.values()], axis=1).reindex(ids)
    print(f"{args.review}: {len(ids)} records")
    for name, (s, cost, failed, models) in res.items():
        print(f"  {name:16s} scored {s.size}, failed calls {failed}, cost ${cost:.4f}, model {sorted(models)}")
    base = df.single_a
    for name in ["single_b", "batch8_order", "batch8_shuffled"]:
        d = (df[name] - base).abs()
        print(f"  {name:16s} vs single_a: identical {(d == 0).mean():.1%} | mean |diff| {d.mean():.4f} | "
              f"max |diff| {d.max():.2f} | Spearman {base.rank().corr(df[name].rank()):.4f}")
    d = (df.batch8_order - df.batch8_shuffled).abs()
    print(f"  batch8_order vs batch8_shuffled: identical {(d == 0).mean():.1%} | max |diff| {d.max():.2f}")
    df.to_csv(out / "scores.csv")


if __name__ == "__main__":
    main()
