"""Zero-shot Jev (typesafe/jev-1.14) on the Akinseloyin et al. 2024 questions, ablation row (user, 2026-12-03).

  .venv/bin/python scripts/jev_akinseloyin.py --split test --estimate        # size and cost, no API call
  .venv/bin/python scripts/jev_akinseloyin.py --split test --reviews CD000996  # pilot
  .venv/bin/python scripts/jev_akinseloyin.py --split test                   # every review of the split

One call per record: state = {"record": {title, abstract}} (as scripts/critq_score.py, title only when there is no
abstract), the review's 4-5 questions (results/critq/questions_akinseloyin_<split>.json) as noul questions q0..q4.
Raw responses cached in results/jev_akinseloyin__<split>/typesafe_jev-1.14/<review>.jsonl; finished records are not
called again. Answers are also written to runs/critq/jev-1.14/answers.jsonl (format of critq_score.py), so
scripts/critq_compare.py can combine them (rule B, mean). A failed call: no answer, reported with its count.
"""
import argparse, json, sys
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
import screening as S  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--split", default="test", choices=["test", "test_other"])
    ap.add_argument("--reviews", nargs="*")
    ap.add_argument("--workers", type=int, default=8)
    ap.add_argument("--estimate", action="store_true")
    args = ap.parse_args()

    Q = {k: v for k, v in json.loads((ROOT / f"results/critq/questions_akinseloyin_{args.split}.json").read_text()).items()
         if not k.startswith("_")}
    bench = ROOT / "data/release/rows/benchmark"
    by_review = {}
    for r, m in zip(open(bench / f"{args.split}.jsonl"), open(bench / f"{args.split}.meta.jsonl")):
        r, m = json.loads(r), json.loads(m)
        if args.reviews and m["review_id"] not in args.reviews:
            continue
        rec = json.loads(r["question"]["instructions"].split("Record:\n", 1)[1])
        qs = {f"q{j}": {"type": "noul", "instructions": q} for j, (_, _, q) in enumerate(Q[m["review_id"]])}
        by_review.setdefault(m["review_id"], []).append((m["record_id"], {"model": S.MODEL, "state": {"record": rec},
                                                                          "questions": qs}))
    n = sum(map(len, by_review.values()))
    if args.estimate:
        chars = sum(len(json.dumps(b)) for v in by_review.values() for _, b in v)
        price = S.price_per_input_token()
        print(f"{n} calls in {len(by_review)} reviews | est. input tokens {chars / 3.06 / 1e6:.1f}M | "
              f"est. cost ${chars / 3.06 * price:.2f}")
        return

    out = S.out_dir(f"jev_akinseloyin__{args.split}")
    ans_f = ROOT / "runs/critq/jev-1.14/answers.jsonl"
    ans_f.parent.mkdir(parents=True, exist_ok=True)
    for rid, items in sorted(by_review.items(), key=lambda kv: len(kv[1])):
        path = out / f"{rid}.jsonl"
        done = {r["record_id"] for r in map(json.loads, path.open()) if "error" not in r["response"]} if path.exists() else set()
        todo = [(i, b) for i, b in items if i not in done]
        with ThreadPoolExecutor(args.workers) as pool, path.open("a") as f:
            futs = {pool.submit(S.call, b): (i, b) for i, b in todo}
            for fut in as_completed(futs):
                resp = fut.result()
                if resp.get("error", "").startswith(("401", "402", "403")):
                    pool.shutdown(cancel_futures=True)
                    raise RuntimeError(resp["error"])
                f.write(json.dumps({"record_id": futs[fut][0], "response": resp}) + "\n")
                f.flush()
        print(f"{rid}: {len(todo)} calls", flush=True)

    # answers file for critq_compare (rebuilt from the whole cache of this split), failed calls and cost
    cost, models, rows, have = 0.0, set(), {}, set()
    for rid in by_review:
        qtext = {f"q{j}": q for j, (_, _, q) in enumerate(Q[rid])}
        for r in map(json.loads, (out / f"{rid}.jsonl").open()):
            resp = r["response"]
            cost += (resp.get("usage") or {}).get("cost") or 0
            models.add(resp.get("model"))
            if "error" in resp:
                continue
            have.add((rid, r["record_id"]))  # a PMID can be in several reviews: count per (review, record)
            for k, a in resp.get("answers", {}).items():
                rows[(r["record_id"], qtext[k])] = {"review_id": rid, "record_id": r["record_id"], "question": qtext[k],
                                                    "p_yes": a.get("noul")}
    failed = n - len(have)
    old = [json.loads(l) for l in ans_f.open()] if ans_f.exists() else []
    keep = [a for a in old if (a["record_id"], a["question"]) not in rows]
    with ans_f.open("w") as f:
        for a in keep + list(rows.values()):
            f.write(json.dumps(a) + "\n")
    print(f"{len(have)} of {n} records answered, {failed} without an answer | models {models} | cost ${cost:.4f}")


if __name__ == "__main__":
    main()
