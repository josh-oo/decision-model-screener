"""Score the PubMedQA test rows (scripts/pubmedqa_rows.py) with one merged run, vLLM, fp32 readout of the option letters.

  ~/.venvs/vllm/bin/python scripts/score_vllm_pubmedqa.py RUN [--limit N] [--tag T] [--mem 0.9]

Same engine settings and readout as scripts/score_vllm.py (LAST pooling, final hidden state, letter logits in fp32),
but with K option letters (here 3: A yes, B no, C maybe) and a softmax over those K. Needs SCREENER_RUNS, ONEJEV,
CUDA_VISIBLE_DEVICES. Writes RUNS/RUN/vllm_pubmedqa<tag>/test_scores.jsonl (record_id, label, p_<option>...) and
speed.jsonl; skips if the scores exist (test: scored once per frozen model).
"""
import argparse, json, sys, time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "release"))
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from screener import RUNS, data  # noqa: E402  (also puts ONEJEV on sys.path)
from train import common  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("run")
ap.add_argument("--limit", type=int, default=0)
ap.add_argument("--tag", default="")
ap.add_argument("--mem", type=float, default=0.9)
args = ap.parse_args()

out_dir = RUNS / args.run / f"vllm_pubmedqa{args.tag}"
if (out_dir / "test_scores.jsonl").exists():
    sys.exit(0)
out_dir.mkdir(exist_ok=True)

import torch  # noqa: E402
from safetensors import safe_open  # noqa: E402
from vllm import LLM  # noqa: E402
from vllm.config import PoolerConfig  # noqa: E402

merged = RUNS / args.run / "merged" / "adapter"
renderer = common.load_bundle(str(merged), load_model=False)
rows = data.read(ROOT / "data/pubmedqa/test.jsonl")
meta = pd.DataFrame(data.read(ROOT / "data/pubmedqa/test.meta.jsonl"))
if args.limit:
    rows, meta = rows[:args.limit], meta[:args.limit]
examples = [common.render_example(r, renderer.render_prompt, 0) for r in rows]
labels = examples[0].labels
assert all(e.labels == labels for e in examples)
slots = renderer.slot_ids[:len(labels)]


def output_rows(path: Path, ids):
    index = path / "model.safetensors.index.json"
    files = (json.loads(index.read_text())["weight_map"] if index.exists()
             else {k: "model.safetensors" for k in safe_open(str(path / "model.safetensors"), "pt").keys()})
    key = next((k for k in files if k.endswith("lm_head.weight")), None) or next(k for k in files if k.endswith("embed_tokens.weight"))
    with safe_open(str(path / files[key]), "pt") as f:
        return f.get_tensor(key)[ids].float(), key


W, w_key = output_rows(merged, slots)
SETTINGS = dict(runner="pooling", convert="embed", dtype="bfloat16", max_model_len=8192, enable_prefix_caching=True,
                mamba_ssm_cache_dtype="bfloat16", max_num_seqs=256, max_num_batched_tokens=8192, seed=0)
llm = LLM(model=str(merged), gpu_memory_utilization=args.mem,
          pooler_config=PoolerConfig(seq_pooling_type="LAST", use_activation=False), **SETTINGS)

prompts = [{"prompt_token_ids": renderer.encode(e.prompt)} for e in examples]
t0 = time.perf_counter()
out = llm.embed(prompts, use_tqdm=False)
h = torch.from_numpy(np.asarray([o.outputs.embedding for o in out], dtype=np.float32))
p = torch.softmax(h @ W.T, -1).numpy()
dt = time.perf_counter() - t0
for j, lab in enumerate(labels):
    meta[f"p_{lab}"] = p[:, j]
meta.to_json(out_dir / "test_scores.jsonl", orient="records", lines=True)
rec = {"run": args.run, "records": len(rows), "options": labels, "seconds": round(dt, 1),
       "readout_weight": w_key, "gpu": torch.cuda.get_device_name(0), "vllm": __import__("vllm").__version__, **SETTINGS}
with open(out_dir / "speed.jsonl", "a") as f:
    f.write(json.dumps(rec) + "\n")
print(json.dumps(rec), flush=True)
