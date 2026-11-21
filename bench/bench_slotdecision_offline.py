"""Offline throughput of Qwen3_5ForSlotDecision (vLLM main) on pre-tokenized slot-layout prompts (physical GPU 0).

  ~/.venvs/vllm-main/bin/python bench/bench_slotdecision_offline.py --model data/models/onejev-0.8b-slot [--out f.jsonl]

The 4,555 records with an abstract of the fixed val sample; per review the prefix (state = review) and one suffix
per article, tokenized as SlotLMStrategy does (scripts/slot_format.py). Like the server's strategy, each review's
prefix is prefilled once first (included in the timing), then every article runs with extra_args prefix_lm_len and
the prefix's cache salt. Prints one RESULT line."""
import argparse, json, math, os, sys, time
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", required=True); ap.add_argument("--out")
    ap.add_argument("--max-batched", type=int, default=65536); ap.add_argument("--extra", default="{}")
    args = ap.parse_args()
    os.environ["CUDA_DEVICE_ORDER"] = "PCI_BUS_ID"; os.environ["CUDA_VISIBLE_DEVICES"] = "0"
    sys.path.insert(0, str(ROOT / "scripts"))
    import slot_format as sf
    from transformers import AutoTokenizer
    from vllm import LLM, SamplingParams
    from vllm.v1.core.sched.prefix_lm_scheduler import prefix_lm_salt, PREFIX_LM_LEN
    tok = AutoTokenizer.from_pretrained(args.model)
    A, B = tok.encode("A", add_special_tokens=False)[0], tok.encode("B", add_special_tokens=False)[0]
    sample = [json.loads(l) for l in open(ROOT / "data/processed/bench/sample5000.jsonl")]
    by = defaultdict(list)
    for r in sample:
        if r["state"]["record"].get("abstract"):
            by[r["meta"]["review_id"]].append(r)
    warm, items = [], []
    for rid, recs in by.items():
        pre, sufs = sf.encode(tok, sf.state(recs[0]["state"]["review"]), [sf.render_suffix(sf.question(r["state"]["record"])) for r in recs])
        salt = prefix_lm_salt(pre, None)
        warm.append(({"prompt_token_ids": pre, "cache_salt": salt}, len(pre)))
        items += [({"prompt_token_ids": pre + s, "cache_salt": salt}, len(pre), r) for s, r in zip(sufs, recs)]
    llm = LLM(model=args.model, dtype="bfloat16", gpu_memory_utilization=0.85, max_num_seqs=512,
              max_num_batched_tokens=args.max_batched, logprobs_mode="raw_logprobs", seed=0, disable_log_stats=False,
              limit_mm_per_prompt={"image": 0, "video": 0}, **json.loads(args.extra))
    sp = lambda P: SamplingParams(max_tokens=1, temperature=0.0, logprobs=2, allowed_token_ids=[A, B], extra_args={PREFIX_LM_LEN: P})
    llm.generate([w for w, _ in warm[-3:]], [sp(P) for _, P in warm[-3:]], use_tqdm=False)   # compile warm-up
    llm.reset_prefix_cache()
    t = time.perf_counter()
    llm.generate([w for w, _ in warm], [sp(P) for _, P in warm], use_tqdm=False)
    outs = llm.generate([i for i, _, _ in items], [sp(P) for _, P, _ in items], use_tqdm=False)
    dt = time.perf_counter() - t
    ntok = sum(len(i["prompt_token_ids"]) for i, _, _ in items)
    print("RESULT " + json.dumps({"engine": "vllm-main SlotDecision offline", "articles": len(items), "reviews": len(warm),
          "seconds": round(dt, 2), "articles_per_s": round(len(items) / dt, 1), "tok_per_s": round(ntok / dt),
          "extra": args.extra}), flush=True)
    if args.out:
        with open(args.out, "w") as f:
            for o, (_, _, r) in zip(outs, items):
                lp = o.outputs[0].logprobs[0]
                a, b = lp[A].logprob, lp[B].logprob
                f.write(json.dumps({"review_id": r["meta"]["review_id"], "record_id": r["meta"]["record_id"],
                                    "p": 1 / (1 + math.exp(b - a))}) + "\n")


if __name__ == "__main__":
    main()
