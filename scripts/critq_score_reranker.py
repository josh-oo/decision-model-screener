"""Per-criterion questions (Akinseloyin et al. 2024) with Qwen3-Reranker, zero-shot or fine-tuned with our recipe
(user, 2026-12-03: same evaluation as Table tab:qa for the reranker, to compare with the decision model).

  ~/.venvs/vllm/bin/python scripts/critq_score_reranker.py QUESTIONS.json MODEL_DIR CACHE_NAME --split test [--reviews R ...]

Input per (record, question): the reranker format the model was trained / scored with (scripts/score_baseline_vllm.py,
scripts/train_reranker.py), with the question in place of the criteria: system prompt of the card,
"<Instruct>: {TASK}\n<Query>: {question}\n<Document>: {title\nabstract}". TASK unchanged (the instruction the fine-tuned
rerankers were trained with; one factor changed: the query). Score = softmax over the logits of "yes" and "no" (fp32
readout from the last hidden state, as score_baseline_vllm.py). Prompts over 8,192 tokens: end of the abstract cut.
The query precedes the document, so (unlike our models, where the record is the cached prefix) only the fixed prefix
is shared between prompts. Answers cached per (record, question) in runs/critq/<CACHE_NAME>/answers.jsonl, same schema
as scripts/critq_score.py, so scripts/akinseloyin_ablation.py reads both.
"""
import argparse, json, sys, time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
from score_baseline_vllm import RERANK_PREFIX, RERANK_SUFFIX, TASK  # noqa: E402

DATA = ROOT / "data/release/rows/benchmark"
MAX_TOKENS = 8192

ap = argparse.ArgumentParser()
ap.add_argument("questions")
ap.add_argument("model")
ap.add_argument("cache_name")
ap.add_argument("--split", required=True, choices=["val", "test", "test_other"])
ap.add_argument("--reviews", nargs="*")
ap.add_argument("--mem", type=float, default=0.9)
args = ap.parse_args()

Q = {k: v for k, v in json.loads(Path(args.questions).read_text()).items() if not k.startswith("_")}
out_dir = ROOT / "runs" / "critq" / args.cache_name
out_dir.mkdir(parents=True, exist_ok=True)
cache_f = out_dir / "answers.jsonl"
done = set()
if cache_f.exists():
    done = {(a["record_id"], a["question"]) for a in map(json.loads, cache_f.open())}

rows = [json.loads(line) for line in open(DATA / f"{args.split}.jsonl")]
meta = [json.loads(line) for line in open(DATA / f"{args.split}.meta.jsonl")]
todo = {}  # review -> list of (record_id, title, abstract, question)
for r, m in zip(rows, meta):
    rid = m["review_id"]
    if args.reviews and rid not in args.reviews:
        continue
    rec = json.loads(r["question"]["instructions"].split("Record:\n", 1)[1])
    title, abstract = (rec.get("title") or "").strip(), (rec.get("abstract") or "").strip()
    for _, _, q in Q[rid]:
        if (m["record_id"], q) not in done:
            todo.setdefault(rid, []).append((m["record_id"], title, abstract, q))
n = sum(map(len, todo.values()))
print(f"{n} (record, question) pairs to score over {len(todo)} reviews; model {args.model}", flush=True)
if not n:
    sys.exit(0)

import numpy as np  # noqa: E402
import torch  # noqa: E402
from safetensors import safe_open  # noqa: E402
from transformers import AutoTokenizer  # noqa: E402
from vllm import LLM  # noqa: E402
from vllm.config import PoolerConfig  # noqa: E402

model = Path(args.model)
tok = AutoTokenizer.from_pretrained(model)
ids = [tok.encode(w, add_special_tokens=False) for w in ("yes", "no")]
assert all(len(i) == 1 for i in ids), ids
ids = [i[0] for i in ids]
index = model / "model.safetensors.index.json"
files = (json.loads(index.read_text())["weight_map"] if index.exists()
         else {k: "model.safetensors" for k in safe_open(str(model / "model.safetensors"), "pt").keys()})
key = next((k for k in files if k.endswith("lm_head.weight")), None) or next(k for k in files if k.endswith("embed_tokens.weight"))
with safe_open(str(model / files[key]), "pt") as f:
    W = f.get_tensor(key)[ids].float()
print("readout weight", key, flush=True)


def render(q, title, abstract):
    record = f"{title}\n{abstract}" if abstract else title
    return RERANK_PREFIX + f"<Instruct>: {TASK}\n<Query>: {q}\n<Document>: {record}" + RERANK_SUFFIX


truncated = 0


def encode(q, title, abstract):
    global truncated
    t = tok.encode(render(q, title, abstract), add_special_tokens=False)
    if len(t) > MAX_TOKENS:
        truncated += 1
        a = tok.encode(abstract, add_special_tokens=False)
        a = a[:max(0, len(a) - (len(t) - MAX_TOKENS) - 8)]
        t = tok.encode(render(q, title, tok.decode(a)), add_special_tokens=False)
        assert len(t) <= MAX_TOKENS, len(t)
    return {"prompt_token_ids": t}


llm = LLM(model=str(model), gpu_memory_utilization=args.mem, runner="pooling", convert="embed", dtype="bfloat16",
          max_model_len=MAX_TOKENS, enable_prefix_caching=True, max_num_seqs=256, max_num_batched_tokens=8192, seed=0,
          pooler_config=PoolerConfig(seq_pooling_type="LAST", use_activation=False))
first = next(iter(todo.values()))[0]
print(tok.decode(encode(first[3], first[1], first[2])["prompt_token_ids"]), flush=True)  # exact first prompt

t_all = time.perf_counter()
for rid, items in sorted(todo.items(), key=lambda kv: len(kv[1])):  # smallest reviews first
    t0 = time.perf_counter()
    for s in range(0, len(items), 4096):
        chunk = items[s:s + 4096]
        out = llm.embed([encode(q, t, a) for _, t, a, q in chunk], use_tqdm=False)
        h = torch.from_numpy(np.asarray([o.outputs.embedding for o in out], dtype=np.float32))
        p = torch.softmax(h @ W.T, -1)[:, 0].numpy()
        with cache_f.open("a") as f:
            for (rec_id, _, _, q), pi in zip(chunk, p):
                f.write(json.dumps({"review_id": rid, "record_id": rec_id, "question": q, "p_yes": float(pi)}) + "\n")
    print(f"{rid}: {len(items)} pairs in {time.perf_counter() - t0:.0f}s", flush=True)
print(f"all done in {time.perf_counter() - t_all:.0f}s; truncated {truncated}", flush=True)
