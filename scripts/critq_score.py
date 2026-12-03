"""Criterion questions on val: every record is asked all yes/no questions of its review at once (record as the shared
state prefix, one branch per question, as OneJev's multi-question requests), with an untrained or trained run.

  ~/.venvs/vllm/bin/python scripts/critq_score.py QUESTIONS.json [--run base_9B_seed0] [--reviews R ...] [--mem 0.9]

State = {"record": {title, abstract}} taken from the benchmark val rows (title only when there is no abstract);
question = noul (yes/no), readout as scripts/score_vllm.py (LAST pooling, fp32 letter logits). Answers are cached per
(record, question text) in runs/critq/<run>/answers.jsonl, so only new or reworded questions are scored.
Needs SCREENER_DATA, SCREENER_RUNS, ONEJEV, CUDA_VISIBLE_DEVICES.
"""
import argparse, json, sys, time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "release"))
import numpy as np  # noqa: E402
from screener import DATA, RUNS, data  # noqa: E402
from train import common  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("questions")
ap.add_argument("--run", default="base_9B_seed0")
ap.add_argument("--reviews", nargs="*")
ap.add_argument("--mem", type=float, default=0.9)
ap.add_argument("--split", default="val", choices=["val", "test", "test_other"])
ap.add_argument("--cache-name", default=None, help="answer cache dir under runs/critq/ (default: the run name; set it "
                "when SCREENER_RUNS is not runs/final, so runs of the same name do not share a cache)")
args = ap.parse_args()

Q = {k: v for k, v in json.loads(Path(args.questions).read_text()).items() if not k.startswith("_")}
out_dir = ROOT / "runs" / "critq" / (args.cache_name or args.run)
out_dir.mkdir(parents=True, exist_ok=True)
cache_f = out_dir / "answers.jsonl"
done = set()
if cache_f.exists():
    done = {(a["record_id"], a["question"]) for a in map(json.loads, cache_f.open())}

rows = data.read(DATA / "rows" / "benchmark" / f"{args.split}.jsonl")
meta = data.read(DATA / "rows" / "benchmark" / f"{args.split}.meta.jsonl")
todo = {}  # review -> list of (record_id, record dict, question)
for r, m in zip(rows, meta):
    rid = m["review_id"]
    if args.reviews and rid not in args.reviews:
        continue
    rec = json.loads(r["question"]["instructions"].split("Record:\n", 1)[1])
    for _, _, q in Q[rid]:
        if (m["record_id"], q) not in done:
            todo.setdefault(rid, []).append((m["record_id"], rec, q))
n = sum(map(len, todo.values()))
print(f"{n} (record, question) pairs to score over {len(todo)} reviews", flush=True)
if not n:
    sys.exit(0)

import torch  # noqa: E402
from safetensors import safe_open  # noqa: E402
from vllm import LLM  # noqa: E402
from vllm.config import PoolerConfig  # noqa: E402

merged = RUNS / args.run / "merged" / "adapter"
renderer = common.load_bundle(str(merged), load_model=False)
yes, no = renderer.slot_ids[:2]
index = merged / "model.safetensors.index.json"
files = (json.loads(index.read_text())["weight_map"] if index.exists()
         else {k: "model.safetensors" for k in safe_open(str(merged / "model.safetensors"), "pt").keys()})
key = next((k for k in files if k.endswith("lm_head.weight")), None) or next(k for k in files if k.endswith("embed_tokens.weight"))
with safe_open(str(merged / files[key]), "pt") as f:
    W = f.get_tensor(key)[[yes, no]].float()
llm = LLM(model=str(merged), gpu_memory_utilization=args.mem, runner="pooling", convert="embed", dtype="bfloat16",
          max_model_len=8192, enable_prefix_caching=True, mamba_ssm_cache_dtype="bfloat16", max_num_seqs=256,
          max_num_batched_tokens=8192, seed=0,
          pooler_config=PoolerConfig(seq_pooling_type="LAST", use_activation=False))


def prompt(rec, q):
    row = {"id": "x", "source": "abstract", "task": "screening", "state": {"record": rec},
           "question": {"type": "noul", "instructions": q}, "target": {"yes": 1.0, "no": 0.0}}
    return {"prompt_token_ids": renderer.encode(common.render_example(row, renderer.render_prompt, 0).prompt)}


t_all = time.perf_counter()
for rid, items in sorted(todo.items(), key=lambda kv: len(kv[1])):  # smallest reviews first: early partial results
    t0 = time.perf_counter()
    for s in range(0, len(items), 4096):  # records stay together: all questions of a record share its prefix
        chunk = items[s:s + 4096]
        out = llm.embed([prompt(rec, q) for _, rec, q in chunk], use_tqdm=False)
        h = torch.from_numpy(np.asarray([o.outputs.embedding for o in out], dtype=np.float32))
        p = torch.softmax(h @ W.T, -1)[:, 0].numpy()
        with cache_f.open("a") as f:
            for (rec_id, _, q), pi in zip(chunk, p):
                f.write(json.dumps({"review_id": rid, "record_id": rec_id, "question": q, "p_yes": float(pi)}) + "\n")
    print(f"{rid}: {len(items)} pairs in {time.perf_counter() - t0:.0f}s", flush=True)
print(f"all done in {time.perf_counter() - t_all:.0f}s", flush=True)
