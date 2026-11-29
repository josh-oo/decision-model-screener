"""Score benchmark splits with vLLM and time each review, with an fp32 readout of the two answer letters.

  ~/.venvs/vllm/bin/python scripts/score_vllm.py RUN [--splits val test test_other] [--mem 0.9] [--limit N] [--tag T]

Why not text generation (release/notebooks/4_serve_vllm.ipynb): vLLM computes the logits in bf16, so P(include) takes
only ~250 distinct values on 27,870 val records and almost every record is tied within its review (FINDINGS entry 30;
pilot 2026-11-28). Instead vLLM runs the model as a pooling model and returns the final hidden state of the last token
(after the final norm, LAST pooling, no activation); the logits of the two letters are computed from it in fp32 with
the output weights in fp32, as model.fp32_readout does in PyTorch. Pilot on 2,000 val records (0.8B): 1,990 distinct
values, Spearman 0.9997 against the PyTorch scores, mean |dp| 0.002.

Needs SCREENER_DATA, SCREENER_RUNS, ONEJEV, CUDA_VISIBLE_DEVICES. RUN must be merged first (RUNS/RUN/merged/adapter;
model.merge in the training venv). One engine per run; per split: warm-up on 256 records, then review by review:
prefix cache reset, all records of the review in one call (they share the review prefix), readout included in the
time, as when screening one review. Writes RUNS/RUN/vllm<tag>/<split>_scores.jsonl (review_id, record_id, p, labels;
format of val_scores), speed_reviews.jsonl (one line per review) and speed.jsonl (per split: sum over reviews, GPU,
settings, whether the prefix cache was on). A split that already has scores is skipped (test: once per frozen model).
"""
import argparse, json, sys, time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "release"))
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from screener import DATA, RUNS, data  # noqa: E402  (also puts ONEJEV on sys.path)
from train import common  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("run")
ap.add_argument("--splits", nargs="+", default=["val", "test", "test_other"])
ap.add_argument("--mem", type=float, default=0.9, help="gpu_memory_utilization")
ap.add_argument("--limit", type=int, default=0, help="pilot: first N records per split")
ap.add_argument("--tag", default="", help="output subdir suffix (pilots)")
args = ap.parse_args()

merged = RUNS / args.run / "merged" / "adapter"
out_dir = RUNS / args.run / f"vllm{args.tag}"
out_dir.mkdir(exist_ok=True)
todo = [s for s in args.splits if not (out_dir / f"{s}_scores.jsonl").exists()]
if not todo:
    sys.exit(0)

import torch  # noqa: E402
from safetensors import safe_open  # noqa: E402
from vllm import LLM  # noqa: E402
from vllm.config import PoolerConfig  # noqa: E402

renderer = common.load_bundle(str(merged), load_model=False)
yes, no = renderer.slot_ids[:2]


def output_rows(path: Path, ids) -> torch.Tensor:
    """Rows of the output layer (lm_head, or the tied input embeddings) for the two letters, in fp32."""
    index = path / "model.safetensors.index.json"
    files = (json.loads(index.read_text())["weight_map"] if index.exists()
             else {k: "model.safetensors" for k in safe_open(str(path / "model.safetensors"), "pt").keys()})
    key = next((k for k in files if k.endswith("lm_head.weight")), None) or next(k for k in files if k.endswith("embed_tokens.weight"))
    with safe_open(str(path / files[key]), "pt") as f:
        return f.get_tensor(key)[ids].float(), key


W, w_key = output_rows(merged, [yes, no])
SETTINGS = dict(runner="pooling", convert="embed", dtype="bfloat16", max_model_len=8192, enable_prefix_caching=True,
                mamba_ssm_cache_dtype="bfloat16", max_num_seqs=256, max_num_batched_tokens=8192, seed=0)
llm = LLM(model=str(merged), gpu_memory_utilization=args.mem,
          pooler_config=PoolerConfig(seq_pooling_type="LAST", use_activation=False), **SETTINGS)
cache_on = bool(llm.llm_engine.vllm_config.cache_config.enable_prefix_caching)


def p_include(prompts) -> np.ndarray:
    out = llm.embed(prompts, use_tqdm=False)
    h = torch.from_numpy(np.asarray([o.outputs.embedding for o in out], dtype=np.float32))
    return torch.softmax(h @ W.T, -1)[:, 0].numpy()


for split in todo:
    rows = data.read(DATA / "rows" / "benchmark" / f"{split}.jsonl")
    meta = pd.DataFrame(data.read(DATA / "rows" / "benchmark" / f"{split}.meta.jsonl"))
    if args.limit:
        rows, meta = rows[:args.limit], meta[:args.limit]
    prompts = [{"prompt_token_ids": renderer.encode(common.render_example(r, renderer.render_prompt, 0).prompt)}
               for r in rows]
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
            tok = sum(len(x["prompt_token_ids"]) for x in batch)
            f.write(json.dumps({"run": args.run, "split": split, "review_id": rid, "records": len(batch),
                                "seconds": round(dt, 2), "records_per_s": round(len(batch) / dt, 1),
                                "prompt_tokens": tok, "prompt_tokens_per_s": round(tok / dt)}) + "\n")
    meta.insert(2, "p", p)
    meta.drop(columns="label_source").to_json(out_dir / f"{split}_scores.jsonl", orient="records", lines=True)
    tokens = sum(len(x["prompt_token_ids"]) for x in prompts)
    rec = {"run": args.run, "split": split, "records": len(rows), "reviews": int(meta.review_id.nunique()),
           "seconds": round(seconds, 1), "records_per_s": round(len(rows) / seconds, 1),
           "timing": "per review, prefix cache reset before each, fp32 readout included", "prompt_tokens": tokens,
           "prompt_tokens_per_s": round(tokens / seconds), "prefix_cache_on": cache_on, "readout_weight": w_key,
           "gpu": torch.cuda.get_device_name(0), "gpu_memory_utilization": args.mem,
           "vllm": __import__("vllm").__version__, **SETTINGS}
    with open(out_dir / "speed.jsonl", "a") as f:
        f.write(json.dumps(rec) + "\n")
    print(json.dumps(rec), flush=True)
