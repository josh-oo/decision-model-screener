"""vLLM offline throughput of a OneJev slot-readout model served as a plain generative Qwen3.5 (physical GPU 0).

  ~/.venvs/vllm/bin/python bench/bench_vllm_slot.py --model <dir> --tok data/processed/bench/tok_slot_abs_rf.jsonl \
      [--prefix-caching] [--out scores.jsonl]

One forward per record: max_tokens 1, only the letters A and B allowed, processed logprobs, so P(include) =
exp(logprob of A) = softmax over the two letter logits, as in OneJev training. The warm-up uses other records and the
prefix cache is reset before timing. Prints one RESULT line (records/s, tokens/s, prefix cache hit rate).
"""
import argparse, json, math, os, time

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", required=True); ap.add_argument("--tok", required=True)
    ap.add_argument("--max-num-seqs", type=int, default=256); ap.add_argument("--max-batched", type=int, default=8192)
    ap.add_argument("--prefix-caching", action="store_true"); ap.add_argument("--out"); ap.add_argument("--tag", default="")
    ap.add_argument("--slot-ids", default="32,33", help="token ids of A and B (printed by make_slot_samples.py)")
    ap.add_argument("--extra", default="{}", help="JSON of extra vllm.LLM arguments, e.g. block_size")
    args = ap.parse_args()
    os.environ["CUDA_DEVICE_ORDER"] = "PCI_BUS_ID"; os.environ["CUDA_VISIBLE_DEVICES"] = "0"
    from vllm import LLM, SamplingParams  # noqa: E402
    A, B = (int(x) for x in args.slot_ids.split(","))
    rows = [json.loads(l) for l in open(args.tok)]
    llm = LLM(model=args.model, dtype="bfloat16", max_model_len=8192, gpu_memory_utilization=0.9,
              max_num_seqs=args.max_num_seqs, max_num_batched_tokens=args.max_batched,
              enable_prefix_caching=args.prefix_caching, logprobs_mode="processed_logprobs", seed=0,
              **json.loads(args.extra))
    sp = SamplingParams(max_tokens=1, temperature=0.0, logprobs=2, allowed_token_ids=[A, B])
    prompts = [{"prompt_token_ids": r["ids"]} for r in rows]
    llm.generate(prompts[-256:][::-1], sp, use_tqdm=False)        # warm-up
    if args.prefix_caching:
        llm.reset_prefix_cache()


    def counters():
        out = {}
        try:
            for m in llm.get_metrics():
                if "prefix_cache" in m.name and hasattr(m, "value"):
                    out[m.name] = m.value
        except Exception as e:  # metrics API differs between versions
            out["error"] = str(e)[:80]
        return out


    c0 = counters()
    t = time.perf_counter()
    outs = llm.generate(prompts, sp, use_tqdm=False)
    dt = time.perf_counter() - t
    c1 = counters()
    ntok = sum(len(r["ids"]) for r in rows)
    p = []
    for o in outs:
        lp = o.outputs[0].logprobs[0]
        p.append(math.exp(lp[A].logprob) if A in lp else 0.0)
    hits = {k: c1[k] - c0.get(k, 0) for k in c1 if isinstance(c1[k], (int, float))}
    print("RESULT " + json.dumps({"engine": "vllm-generate", "tag": args.tag, "n": len(rows), "prefix_caching": args.prefix_caching,
          "max_batched": args.max_batched, "extra": args.extra, "seconds": round(dt, 2), "rec_per_s": round(len(rows) / dt, 1),
          "tok_per_s": round(ntok / dt), "prefix_cache": hits}), flush=True)
    if args.out:
        with open(args.out, "w") as f:
            for r, pp in zip(rows, p):
                f.write(json.dumps({"row": r["row"], "review_id": r["review_id"], "record_id": r["record_id"], "p": pp}) + "\n")


if __name__ == "__main__":
    main()
