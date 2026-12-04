"""Zero-shot screening with MedJev-4B (helloimsaif/medjev-4b-lora) and its base, val reviews only (user, 2026-12-01).

  ~/.venvs/vllm/bin/python scripts/score_medjev4b_val.py MODEL_DIR NAME [--limit N] [--tag T]

MODEL_DIR: data/models/medjev-4b-merged (adapter merged) or data/models/Qwen3.5-4B-text (control, same base without
the adapter); both from scripts/merge_medjev4b.py. Prompt as the adapter's own medjev.py (@06383f4a): its SYSTEM
message, user = json.dumps({"state", "question", "options": [{"id", "description"}]}), chat template with
enable_thinking=False, p = softmax over the first tokens of the option ids. Our screening rows unchanged: state =
row state, question = the Noul instructions (inclusion statement + record). Option texts (ours, fixed before
scoring; the Noul has no criteria): yes / no below. vLLM pooling (LAST) + fp32 readout from the output embedding
rows, as scripts/score_trec_ct.py. Never drops a record (max_model_len 16,384; asserts every prompt fits).
Writes runs/final/<NAME><tag>/vllm/val_scores.jsonl (scripts/compare_run_sets.py --scores vllm) and speed.jsonl.
"""
import argparse, json, time
from pathlib import Path

import numpy as np
import torch

ROOT = Path(__file__).resolve().parent.parent
SYSTEM = ("You are a decision model. You are given a state, a question and a list of options. "
          "Choose the single option that best answers the question and reply with that option id only.")
OPTIONS = {"yes": "The statement is true for this record.", "no": "The statement is false for this record."}
MAX_LEN = 16384

ap = argparse.ArgumentParser()
ap.add_argument("model"); ap.add_argument("name")
ap.add_argument("--limit", type=int, default=0); ap.add_argument("--tag", default="")
ap.add_argument("--mem", type=float, default=0.85)
args = ap.parse_args()
out = ROOT / f"runs/final/{args.name}{args.tag}/vllm"
out.mkdir(parents=True, exist_ok=True)

from safetensors import safe_open  # noqa: E402
from transformers import AutoTokenizer  # noqa: E402
from vllm import LLM  # noqa: E402
from vllm.config import PoolerConfig  # noqa: E402

model = ROOT / args.model
tok = AutoTokenizer.from_pretrained(model)
ids = [tok.encode(k, add_special_tokens=False)[0] for k in OPTIONS]
assert len(set(ids)) == len(ids), ids


def output_rows(path: Path, ids):
    index = path / "model.safetensors.index.json"
    files = (json.loads(index.read_text())["weight_map"] if index.exists()
             else {k: "model.safetensors" for k in safe_open(str(path / "model.safetensors"), "pt").keys()})
    key = (next((k for k in files if k.endswith("lm_head.weight")), None)
           or next(k for k in files if k.endswith("embed_tokens.weight")))
    with safe_open(str(path / files[key]), "pt") as f:
        return f.get_tensor(key)[ids].float(), key


rows = [json.loads(l) for l in open(ROOT / "data/release/rows/benchmark/val.jsonl")]
metas = [json.loads(l) for l in open(ROOT / "data/release/rows/benchmark/val.meta.jsonl")]
if args.limit:
    rows, metas = rows[:args.limit], metas[:args.limit]
prompts = []
for r in rows:
    user = json.dumps({"state": r["state"], "question": r["question"]["instructions"],
                       "options": [{"id": k, "description": v} for k, v in OPTIONS.items()]}, ensure_ascii=False)
    t = tok.apply_chat_template([{"role": "system", "content": SYSTEM}, {"role": "user", "content": user}],
                                add_generation_prompt=True, enable_thinking=False, tokenize=True)
    t = list(t["input_ids"] if isinstance(t, dict) or hasattr(t, "keys") else t)
    assert len(t) <= MAX_LEN, len(t)
    prompts.append({"prompt_token_ids": t})
print(tok.decode(prompts[0]["prompt_token_ids"]), flush=True)

W, w_key = output_rows(model, ids)
SETTINGS = dict(runner="pooling", convert="embed", dtype="bfloat16", max_model_len=MAX_LEN, enable_prefix_caching=True,
                max_num_seqs=256, max_num_batched_tokens=16384, seed=0, mamba_ssm_cache_dtype="bfloat16")
llm = LLM(model=str(model), gpu_memory_utilization=args.mem,
          pooler_config=PoolerConfig(seq_pooling_type="LAST", use_activation=False), **SETTINGS)
t0 = time.perf_counter()
res = llm.embed(prompts, use_tqdm=False)
h = torch.from_numpy(np.asarray([o.outputs.embedding for o in res], dtype=np.float32))
P = torch.softmax(h @ W.T, -1).numpy()
dt = time.perf_counter() - t0
assert np.isfinite(P).all()
with open(out / "val_scores.jsonl", "w") as f:
    for mt, x in zip(metas, P[:, 0]):
        f.write(json.dumps({"review_id": mt["review_id"], "record_id": mt["record_id"], "p": float(x),
                            "label_abstract": mt["label_abstract"], "label_final": mt["label_final"]}) + "\n")
rec = {"name": args.name, "model": args.model, "records": len(rows), "seconds": round(dt, 1),
       "records_per_s": round(len(rows) / dt, 1), "prompt_tokens": sum(len(p["prompt_token_ids"]) for p in prompts),
       "readout_weight": w_key, "options": OPTIONS, "gpu": torch.cuda.get_device_name(0),
       "vllm": __import__("vllm").__version__, **SETTINGS}
with open(out / "speed.jsonl", "a") as f:
    f.write(json.dumps(rec) + "\n")
print(json.dumps(rec))
