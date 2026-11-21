"""Throughput of a running Qwen3_5ForSlotDecision server (/v1/systemone) with k articles per request.

  ~/.venvs/vllm-main/bin/python bench/bench_slot_server.py --port 8417 --k 16 [--out scores.jsonl]

The 4,555 records with an abstract of the fixed val sample, grouped by review in sample order, k articles per request
(state = the review, one noul question per article, as in scripts/slot_format.py). About 256 articles in flight.
Prints one RESULT line with articles/s."""
import argparse, asyncio, json, sys, time
from collections import defaultdict
from pathlib import Path

import httpx

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import slot_format as sf  # noqa: E402


async def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, default=8417); ap.add_argument("--k", type=int, required=True)
    ap.add_argument("--inflight", type=int, default=256); ap.add_argument("--out")
    args = ap.parse_args()
    sample = [json.loads(l) for l in open(ROOT / "data/processed/bench/sample5000.jsonl")]
    by_review = defaultdict(list)
    for r in sample:
        if r["state"]["record"].get("abstract"):
            by_review[r["meta"]["review_id"]].append(r)
    reqs = []
    for rid, recs in by_review.items():
        for i in range(0, len(recs), args.k):
            chunk = recs[i:i + args.k]
            reqs.append((chunk, {"model": "slot", "state": sf.state(chunk[0]["state"]["review"]),
                                 "questions": {f"a{j}": {"type": "noul", "instructions": sf.question(r["state"]["record"])}
                                               for j, r in enumerate(chunk)}}))
    sem = asyncio.Semaphore(max(1, args.inflight // args.k))
    out = []
    async with httpx.AsyncClient(timeout=600, limits=httpx.Limits(max_connections=512)) as client:
        async def one(chunk, body):
            async with sem:
                r = await client.post(f"http://127.0.0.1:{args.port}/v1/systemone", json=body)
                r.raise_for_status()
                ans = r.json()["answers"]
                for j, rec in enumerate(chunk):
                    out.append({"review_id": rec["meta"]["review_id"], "record_id": rec["meta"]["record_id"],
                                "p": ans[f"a{j}"]["noul"] if "noul" in ans[f"a{j}"] else ans[f"a{j}"]})
        await one(*reqs[0])   # warm-up
        out.clear()
        t = time.perf_counter()
        await asyncio.gather(*(one(c, b) for c, b in reqs))
        dt = time.perf_counter() - t
    n = sum(len(c) for c, _ in reqs)
    print("RESULT " + json.dumps({"k": args.k, "requests": len(reqs), "articles": n, "seconds": round(dt, 2),
                                  "articles_per_s": round(n / dt, 1)}), flush=True)
    if args.out:
        with open(args.out, "w") as f:
            for o in out:
                f.write(json.dumps(o) + "\n")


asyncio.run(main())
