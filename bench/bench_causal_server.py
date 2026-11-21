"""Throughput of the causal slot model (the 246/s setup) behind a vLLM OpenAI server, /v1/completions with token ids.

  ~/.venvs/vllm/bin/python bench/bench_causal_server.py --port 8418 --tok data/processed/bench/tok_slot_abs_rf.jsonl
One request per article (max_tokens 1, only A/B allowed, logprobs), about --inflight requests at once, in review order.
Prints one RESULT line."""
import argparse, asyncio, json, time

import httpx


async def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, default=8418); ap.add_argument("--tok", required=True)
    ap.add_argument("--inflight", type=int, default=256)
    args = ap.parse_args()
    rows = [json.loads(l) for l in open(args.tok)]
    sem = asyncio.Semaphore(args.inflight)
    async with httpx.AsyncClient(timeout=600, limits=httpx.Limits(max_connections=1024)) as client:
        async def one(r):
            async with sem:
                res = await client.post(f"http://127.0.0.1:{args.port}/v1/completions", json={
                    "model": "causal", "prompt": r["ids"], "max_tokens": 1, "temperature": 0.0, "logprobs": 2,
                    "allowed_token_ids": [32, 33]})
                res.raise_for_status()
        await one(rows[0])
        t = time.perf_counter()
        await asyncio.gather(*(one(r) for r in rows))
        dt = time.perf_counter() - t
    print("RESULT " + json.dumps({"engine": "vllm 0.34 server, causal slot model", "articles": len(rows),
                                  "seconds": round(dt, 2), "articles_per_s": round(len(rows) / dt, 1)}), flush=True)

asyncio.run(main())
