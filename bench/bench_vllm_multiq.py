"""vLLM throughput of the Clef joint-schema model with several articles per request (physical GPU 0). Speed only.

  ~/.venvs/vllm/bin/python bench/bench_vllm_multiq.py --model runs/<run>/merged/<adapter> --tok data/processed/bench/tok_multiq_k8.jsonl
Prints one RESULT line with articles/s (records/s comparable with bench_vllm.py) and requests/s."""
import argparse, json, os, time


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model"); ap.add_argument("--tok"); ap.add_argument("--max-batched", type=int, default=16384)
    ap.add_argument("--tag", default="")
    args = ap.parse_args()
    os.environ["CUDA_DEVICE_ORDER"] = "PCI_BUS_ID"; os.environ["CUDA_VISIBLE_DEVICES"] = "0"
    from vllm import LLM, PoolingParams
    rows = [json.loads(l) for l in open(args.tok)]
    llm = LLM(model=args.model, runner="pooling", dtype="bfloat16", max_model_len=16384, gpu_memory_utilization=0.9,
              max_num_seqs=256, max_num_batched_tokens=args.max_batched, seed=0)
    prompts = [{"prompt_token_ids": r["ids"]} for r in rows]
    params = [PoolingParams(task="token_classify", extra_kwargs={"joint_schema": r["schema"]}) for r in rows]
    llm.encode(prompts[:64], params[:64], use_tqdm=False, pooling_task="token_classify")   # warm-up
    t = time.perf_counter()
    outs = llm.encode(prompts, params, use_tqdm=False, pooling_task="token_classify")
    dt = time.perf_counter() - t
    n_art = sum(r["n_articles"] for r in rows)
    assert all(len(o.outputs.data) == 2 * r["n_articles"] for o, r in zip(outs, rows)), "missing option outputs"
    print("RESULT " + json.dumps({"tag": args.tag, "requests": len(rows), "articles": n_art, "seconds": round(dt, 2),
          "articles_per_s": round(n_art / dt, 1), "tok_per_s": round(sum(len(r["ids"]) for r in rows) / dt)}), flush=True)


if __name__ == "__main__":
    main()
