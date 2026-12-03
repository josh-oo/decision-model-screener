"""Local scoring server for criterion questions (for scripts/gepa_questions.py, which runs GEPA in .venv without vLLM).

  CUDA_VISIBLE_DEVICES=1 ~/.venvs/vllm/bin/python scripts/critq_score_server.py --run base_0.8B_seed0 --port 8765

POST /score  {"pairs": [{"record": {"title":..., "abstract":...}, "question": "..."}, ...]}  ->  {"p_yes": [...]}
Same prompt and readout as scripts/critq_score.py (state = {"record": ...}, noul question, LAST pooling, fp32 letter
logits). Answers are cached in memory and in runs/critq/<run>/server_answers.jsonl, keyed by sha1(record JSON +
question). Needs SCREENER_RUNS, ONEJEV. Listens on 127.0.0.1 only.
"""
import argparse, hashlib, json, sys, threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "release"))
import numpy as np  # noqa: E402
from screener import RUNS  # noqa: E402
from train import common  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("--run", default="base_0.8B_seed0")
ap.add_argument("--port", type=int, default=8765)
ap.add_argument("--mem", type=float, default=0.5)
args = ap.parse_args()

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
          max_num_batched_tokens=8192, seed=0, pooler_config=PoolerConfig(seq_pooling_type="LAST", use_activation=False))

cache_f = ROOT / "runs/critq" / args.run / "server_answers.jsonl"
cache_f.parent.mkdir(parents=True, exist_ok=True)
cache = {}
if cache_f.exists():
    for line in open(cache_f):
        r = json.loads(line)
        cache[r["key"]] = r["p_yes"]
lock = threading.Lock()


def k(rec, q):
    return hashlib.sha1((json.dumps(rec, sort_keys=True, ensure_ascii=False) + "\n" + q).encode()).hexdigest()


def prompt(rec, q):
    row = {"id": "x", "source": "abstract", "task": "screening", "state": {"record": rec},
           "question": {"type": "noul", "instructions": q}, "target": {"yes": 1.0, "no": 0.0}}
    return {"prompt_token_ids": renderer.encode(common.render_example(row, renderer.render_prompt, 0).prompt)}


def score(pairs):
    keys = [k(p["record"], p["question"]) for p in pairs]
    with lock:  # one engine call at a time
        todo = {}
        for kk, p in zip(keys, pairs):
            if kk not in cache:
                todo.setdefault(kk, p)
        if todo:
            items = list(todo.items())
            out = llm.embed([prompt(p["record"], p["question"]) for _, p in items], use_tqdm=False)
            h = torch.from_numpy(np.asarray([o.outputs.embedding for o in out], dtype=np.float32))
            pv = torch.softmax(h @ W.T, -1)[:, 0].numpy()
            with cache_f.open("a") as f:
                for (kk, _), pi in zip(items, pv):
                    cache[kk] = float(pi)
                    f.write(json.dumps({"key": kk, "p_yes": float(pi)}) + "\n")
    return [cache[kk] for kk in keys]


class H(BaseHTTPRequestHandler):
    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        data = json.dumps({"p_yes": score(body["pairs"])}).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def log_message(self, *a):
        pass


print(f"ready on 127.0.0.1:{args.port} ({args.run}, {len(cache)} cached answers)", flush=True)
ThreadingHTTPServer(("127.0.0.1", args.port), H).serve_forever()
