"""Zero-shot baselines on the benchmark splits with vLLM: Qwen3-Reranker (0.6B, 4B) and Qwen3.5 prompted for yes/no
(0.8B, 4B, 9B). No training of any kind, no label of any review used; each prompt is fixed before scoring (decision
2026-11-29, paper/NOTES.md "Baselines") and the same for every review and split.

  ~/.venvs/vllm/bin/python scripts/score_baseline_vllm.py KIND MODEL_DIR NAME [--splits val test test_other] [--limit N]

KIND = reranker | prompted. MODEL_DIR = local snapshot (data/models/<name>, revision in data/models/_meta/<name>.json).
Input per record: the review's criteria (the same text our models get, state.review.criteria) and the record's title
and abstract (title only if there is no abstract), from data/release/rows/benchmark/<split>.jsonl.

- reranker: the format of the Qwen3-Reranker model card (transformers example): system prompt of the card, user
  "<Instruct>: {task}\n<Query>: {criteria}\n<Document>: {record}", suffix "<|im_end|>\n<|im_start|>assistant\n
  <think>\n\n</think>\n\n"; score = softmax over the logits of "no" and "yes". The card recommends a task-specific
  instruction; ours is TASK below, written once from the question our models get.
- prompted: Qwen3.5 chat template, non-thinking (enable_thinking=False; the 0.8B defaults to it, the 4B and 9B do
  not), one user message (PROMPT below). Score = (p(yes) + p(Yes)) / (p(yes) + p(Yes) + p(no) + p(No)) from the
  logits of the four tokens at the first answer position.

Readout as scripts/score_vllm.py: vLLM pooling runner returns the last token's final hidden state; the logits of the
answer tokens are computed from it in fp32 with the output weights in fp32 (avoids bf16 ties, FINDINGS entry 30).
Prompts longer than MAX_TOKENS are shortened by cutting the end of the abstract (the question stays); the count is
logged. Never drops a record. Timed per review with the prefix cache reset, as our models.
Writes runs/baselines/<NAME>/vllm/{<split>_scores.jsonl, speed_reviews.jsonl, speed.jsonl}; a split that already has
scores is skipped (test: scored once).
"""
import argparse, json, sys, time
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data/release/rows/benchmark"
MAX_TOKENS = 8192

TASK = ("Given the selection criteria of a systematic review, judge whether the study record (title and abstract) "
        "meets all inclusion criteria and none of the exclusion criteria, so that it should be included in the review")
RERANK_PREFIX = ("<|im_start|>system\nJudge whether the Document meets the requirements based on the Query and the "
                 "Instruct provided. Note that the answer can only be \"yes\" or \"no\".<|im_end|>\n<|im_start|>user\n")
RERANK_SUFFIX = "<|im_end|>\n<|im_start|>assistant\n<think>\n\n</think>\n\n"
PROMPT = ("Below are the selection criteria of a systematic review and one record (title and abstract) from the "
          "review's literature search.\n\nSelection criteria:\n{criteria}\n\nRecord:\n{record}\n\n"
          "Should the record be included in the systematic review, that is, does it meet all inclusion criteria and "
          "none of the exclusion criteria? Answer with yes or no.")

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("kind", choices=["reranker", "prompted"])
    ap.add_argument("model")
    ap.add_argument("name")
    ap.add_argument("--splits", nargs="+", default=["val", "test", "test_other"])
    ap.add_argument("--mem", type=float, default=0.9)
    ap.add_argument("--limit", type=int, default=0, help="pilot: first N records per split")
    ap.add_argument("--tag", default="")
    args = ap.parse_args()

    out_dir = ROOT / "runs/baselines" / args.name / f"vllm{args.tag}"
    out_dir.mkdir(parents=True, exist_ok=True)
    todo = [s for s in args.splits if not (out_dir / f"{s}_scores.jsonl").exists()]
    if not todo:
        return

    import torch  # noqa: E402
    from safetensors import safe_open  # noqa: E402
    from transformers import AutoTokenizer  # noqa: E402
    from vllm import LLM  # noqa: E402
    from vllm.config import PoolerConfig  # noqa: E402

    model = Path(args.model)
    tok = AutoTokenizer.from_pretrained(model)
    words = ["yes", "no"] if args.kind == "reranker" else ["yes", "Yes", "no", "No"]
    ids = [tok.encode(w, add_special_tokens=False) for w in words]
    assert all(len(i) == 1 for i in ids), ids
    ids = [i[0] for i in ids]


    def output_rows(path: Path, ids):
        index = path / "model.safetensors.index.json"
        files = (json.loads(index.read_text())["weight_map"] if index.exists()
                 else {k: "model.safetensors" for k in safe_open(str(path / "model.safetensors"), "pt").keys()})
        key = (next((k for k in files if k.endswith("lm_head.weight")), None)
               or next(k for k in files if k.endswith("embed_tokens.weight")))
        with safe_open(str(path / files[key]), "pt") as f:
            return f.get_tensor(key)[ids].float(), key


    W, w_key = output_rows(model, ids)


    def record_text(row):
        rec = json.loads(row["question"]["instructions"].split("Record:\n", 1)[1])
        title, abstract = (rec.get("title") or "").strip(), (rec.get("abstract") or "").strip()
        return title, abstract


    def render(criteria, title, abstract):
        record = f"{title}\n{abstract}" if abstract else title
        if args.kind == "reranker":
            return RERANK_PREFIX + f"<Instruct>: {TASK}\n<Query>: {criteria}\n<Document>: {record}" + RERANK_SUFFIX
        msgs = [{"role": "user", "content": PROMPT.format(criteria=criteria, record=record)}]
        return tok.apply_chat_template(msgs, tokenize=False, add_generation_prompt=True, enable_thinking=False)


    def encode(row, stats):
        criteria = row["state"]["review"]["criteria"]
        title, abstract = record_text(row)
        t = tok.encode(render(criteria, title, abstract), add_special_tokens=False)
        if len(t) > MAX_TOKENS:   # cut the end of the abstract until the prompt fits; the question stays
            stats["truncated"] += 1
            a = tok.encode(abstract, add_special_tokens=False)
            a = a[:max(0, len(a) - (len(t) - MAX_TOKENS) - 8)]
            t = tok.encode(render(criteria, title, tok.decode(a)), add_special_tokens=False)
            assert len(t) <= MAX_TOKENS, (row["id"], len(t))
        return {"prompt_token_ids": t}


    SETTINGS = dict(runner="pooling", convert="embed", dtype="bfloat16", max_model_len=MAX_TOKENS,
                    enable_prefix_caching=True, max_num_seqs=256, max_num_batched_tokens=8192, seed=0)
    if args.kind == "prompted":
        SETTINGS["mamba_ssm_cache_dtype"] = "bfloat16"   # Qwen3.5 Gated DeltaNet layers, as for our models
    llm = LLM(model=str(model), gpu_memory_utilization=args.mem,
              pooler_config=PoolerConfig(seq_pooling_type="LAST", use_activation=False), **SETTINGS)
    cache_on = bool(llm.llm_engine.vllm_config.cache_config.enable_prefix_caching)


    def p_include(prompts) -> np.ndarray:
        out = llm.embed(prompts, use_tqdm=False)
        h = torch.from_numpy(np.asarray([o.outputs.embedding for o in out], dtype=np.float32))
        p = torch.softmax(h @ W.T, -1).numpy()
        return p[:, 0] if args.kind == "reranker" else p[:, 0] + p[:, 1]


    for split in todo:
        rows = [json.loads(line) for line in open(DATA / f"{split}.jsonl")]
        meta = pd.DataFrame([json.loads(line) for line in open(DATA / f"{split}.meta.jsonl")])
        if args.limit:
            rows, meta = rows[:args.limit], meta[:args.limit]
        assert [r["id"] for r in rows] == (meta.review_id + "|" + meta.record_id).tolist()
        stats = {"truncated": 0}
        prompts = [encode(r, stats) for r in rows]
        if split == todo[0]:
            print(tok.decode(prompts[0]["prompt_token_ids"]), flush=True)   # the exact first prompt, for the log
        p_include(prompts[:256])
        p, seconds = np.zeros(len(prompts)), 0.0
        with open(out_dir / "speed_reviews.jsonl", "a") as f:
            for rid, idx in meta.groupby("review_id", sort=False).indices.items():
                batch = [prompts[i] for i in idx]
                llm.reset_prefix_cache()
                t0 = time.perf_counter()
                p[idx] = p_include(batch)
                dt = time.perf_counter() - t0
                seconds += dt
                ntok = sum(len(x["prompt_token_ids"]) for x in batch)
                f.write(json.dumps({"run": args.name, "split": split, "review_id": rid, "records": len(batch),
                                    "seconds": round(dt, 2), "records_per_s": round(len(batch) / dt, 1),
                                    "prompt_tokens": ntok, "prompt_tokens_per_s": round(ntok / dt)}) + "\n")
        assert np.isfinite(p).all()
        meta.insert(2, "p", p)
        meta.drop(columns="label_source").to_json(out_dir / f"{split}_scores.jsonl", orient="records", lines=True)
        tokens = sum(len(x["prompt_token_ids"]) for x in prompts)
        meta_file = model / "_meta.json"   # fine-tuned models (scripts/train_reranker.py) carry their own
        meta_rev = json.loads((meta_file if meta_file.exists() else ROOT / "data/models/_meta" / f"{model.name}.json").read_text())
        rec = {"run": args.name, "kind": args.kind, "model": meta_rev["id"], "revision": meta_rev["sha"], "split": split,
               "records": len(rows), "reviews": int(meta.review_id.nunique()), "truncated": stats["truncated"],
               "distinct_p": int(len(np.unique(p))), "seconds": round(seconds, 1),
               "records_per_s": round(len(rows) / seconds, 1), "prompt_tokens": tokens,
               "prompt_tokens_per_s": round(tokens / seconds), "prefix_cache_on": cache_on, "readout_weight": w_key,
               "answer_tokens": dict(zip(words, ids)), "gpu": torch.cuda.get_device_name(0),
               "gpu_memory_utilization": args.mem, "vllm": __import__("vllm").__version__, **SETTINGS}
        with open(out_dir / "speed.jsonl", "a") as f:
            f.write(json.dumps(rec) + "\n")
        print(json.dumps(rec), flush=True)


if __name__ == "__main__":   # vLLM spawns its engine process, which re-imports this file
    main()
