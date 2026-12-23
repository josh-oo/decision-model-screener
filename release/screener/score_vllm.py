"""Score every record of benchmark splits with vLLM, one review at a time.

  python -m screener.score_vllm RUN test      (RUN merged first: model.merge)

vLLM returns the last hidden state of each prompt; the logits of the two answer letters are computed from it in fp32
(in bf16 many records of a review would tie). Writes RUNS/RUN/<split>_scores.jsonl and <split>_speed.csv.
"""
import json
import sys
import time

import numpy as np
import pandas as pd
import torch
from safetensors import safe_open

from . import DATA, RUNS, data


def output_rows(path, ids):
    """The output layer's rows for the answer letters, in fp32 (the input embeddings if the two are tied)."""
    index = path / "model.safetensors.index.json"
    if index.exists():
        files = json.loads(index.read_text())["weight_map"]
    else:
        with safe_open(str(path / "model.safetensors"), "pt") as f:
            files = dict.fromkeys(f.keys(), "model.safetensors")
    key = next((k for k in files if k.endswith("lm_head.weight")), None) or next(
        k for k in files if k.endswith("embed_tokens.weight"))
    with safe_open(str(path / files[key]), "pt") as f:
        return f.get_tensor(key)[ids].float()


def main(run, splits):
    splits = [s for s in splits if not (RUNS / run / f"{s}_scores.jsonl").exists()]
    if not splits:
        return print(f"{run} is already scored")
    from train import common
    from vllm import LLM
    from vllm.config import PoolerConfig

    merged = RUNS / run / "merged" / "adapter"
    renderer = common.load_bundle(str(merged), load_model=False)
    weight = output_rows(merged, renderer.slot_ids[:2])
    llm = LLM(model=str(merged), runner="pooling", convert="embed", dtype="bfloat16", max_model_len=8192,
              enable_prefix_caching=True, mamba_ssm_cache_dtype="bfloat16", max_num_seqs=256,
              max_num_batched_tokens=8192, gpu_memory_utilization=0.9, seed=0,
              pooler_config=PoolerConfig(seq_pooling_type="LAST", use_activation=False))

    def p_include(prompts):
        out = llm.embed(prompts, use_tqdm=False)
        hidden = torch.from_numpy(np.asarray([o.outputs.embedding for o in out], dtype=np.float32))
        return torch.softmax(hidden @ weight.T, -1)[:, 0].numpy()

    for split in splits:
        rows = data.read(DATA / "rows" / "benchmark" / f"{split}.jsonl")
        scores = pd.DataFrame(data.read(DATA / "rows" / "benchmark" / f"{split}.meta.jsonl"))
        prompts = [{"prompt_token_ids": renderer.encode(common.render_example(r, renderer.render_prompt, 0).prompt)}
                   for r in rows]
        p_include(prompts[:256])   # warm-up
        p, speed = np.zeros(len(rows)), []
        for review, idx in scores.groupby("review_id", sort=False).indices.items():
            llm.reset_prefix_cache()
            start = time.perf_counter()
            p[idx] = p_include([prompts[i] for i in idx])
            speed.append({"review_id": review, "records_per_s": len(idx) / (time.perf_counter() - start)})
        scores.insert(2, "p", p)
        pd.DataFrame(speed).to_csv(RUNS / run / f"{split}_speed.csv", index=False)
        scores.drop(columns="label_source").to_json(RUNS / run / f"{split}_scores.jsonl", orient="records", lines=True)
        print(f"{run} {split}: {len(rows):,} records scored", flush=True)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2:])
