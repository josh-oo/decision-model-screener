"""Screening as a three-option question for Qwen3-Reranker (user, 2026-12-04: decision model and reranker, trained on
the same data, compared on the three-option task). Val only; design in paper/NOTES.md 2026-12-04, fixed before scoring.

  ~/.venvs/vllm/bin/python scripts/screen3_score_reranker.py MODEL_DIR NAME [--reviews R ...]

A reranker answers yes/no only, so it is asked once per option: the format of Table tab:reranker
(scripts/score_baseline_vllm.py: card system prompt, "<Instruct>: ...\n<Query>: {criteria}\n<Document>: {record}"), with
the screening instruction TASK replaced by one instruction per option that carries the decision model's option text
unchanged (OPTIONS of scripts/screen3_score.py):
  "Given the selection criteria of a systematic review, judge whether this statement is true of the study record
   (title and abstract): {option text}"
Query (criteria) and Document (record) unchanged. Per option the reranker's score is its log-odds
s_k = logit(yes) - logit(no) (fp32 readout from the last hidden state, as score_baseline_vllm.py); the three options
are combined by a softmax over s_k -> p_include, p_unclear, p_exclude (the counterpart of the decision model's softmax
over its option slots). The per-option P(yes) are stored as well. Prompts over 8,192 tokens: end of the abstract cut.
Writes runs/screen3/rr_<NAME>/val_scores.jsonl (same schema as scripts/screen3_score.py, plus yes_<option>) and
speed.jsonl. Never drops a record; existing scores are skipped.
"""
import argparse, json, sys, time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
from score_baseline_vllm import RERANK_PREFIX, RERANK_SUFFIX  # noqa: E402

DATA = ROOT / "data/release/rows/benchmark"
MAX_TOKENS = 8192
OPTIONS = {"include": "The record meets all inclusion criteria and none of the exclusion criteria.",
           "unclear": "The record may meet the criteria, but its title and abstract do not give enough information to "
                      "decide; the full text is needed.",
           "exclude": "The record does not meet the inclusion criteria, or it meets an exclusion criterion."}
INSTRUCT = ("Given the selection criteria of a systematic review, judge whether this statement is true of the study "
            "record (title and abstract): {option}")

ap = argparse.ArgumentParser()
ap.add_argument("model")
ap.add_argument("name")
ap.add_argument("--reviews", nargs="*")
ap.add_argument("--tag", default="")
ap.add_argument("--mem", type=float, default=0.9)
args = ap.parse_args()

# the option texts must be the decision model's, character for character
src = (ROOT / "scripts/screen3_score.py").read_text()
assert all(json.dumps(v)[1:-1][:60] in src for v in OPTIONS.values())

out_dir = ROOT / "runs/screen3" / f"rr_{args.name}{args.tag}"
out_dir.mkdir(parents=True, exist_ok=True)
out_f = out_dir / "val_scores.jsonl"
if out_f.exists():
    print("scores exist, skipped:", out_f)
    sys.exit(0)

rows = [json.loads(l) for l in open(DATA / "val.jsonl")]
meta = [json.loads(l) for l in open(DATA / "val.meta.jsonl")]
keep = [i for i, m in enumerate(meta) if not args.reviews or m["review_id"] in args.reviews]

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

truncated = 0


def render(opt, criteria, title, abstract):
    record = f"{title}\n{abstract}" if abstract else title
    return (RERANK_PREFIX + f"<Instruct>: {INSTRUCT.format(option=OPTIONS[opt])}\n<Query>: {criteria}\n"
            f"<Document>: {record}" + RERANK_SUFFIX)


def encode(opt, row):
    global truncated
    criteria = row["state"]["review"]["criteria"]
    rec = json.loads(row["question"]["instructions"].split("Record:\n", 1)[1])
    title, abstract = (rec.get("title") or "").strip(), (rec.get("abstract") or "").strip()
    t = tok.encode(render(opt, criteria, title, abstract), add_special_tokens=False)
    if len(t) > MAX_TOKENS:
        truncated += 1
        a = tok.encode(abstract, add_special_tokens=False)
        a = a[:max(0, len(a) - (len(t) - MAX_TOKENS) - 8)]
        t = tok.encode(render(opt, criteria, title, tok.decode(a)), add_special_tokens=False)
        assert len(t) <= MAX_TOKENS, (row["id"], len(t))
    return {"prompt_token_ids": t}


# option-major within each review, so the shared prefix (instruction + criteria) stays cached
order = [(opt, i) for rid in dict.fromkeys(meta[i]["review_id"] for i in keep)
         for opt in OPTIONS for i in keep if meta[i]["review_id"] == rid]
prompts = [encode(opt, rows[i]) for opt, i in order]
print(tok.decode(prompts[0]["prompt_token_ids"])[:3000], flush=True)
print("readout", key, "prompts", len(prompts), "truncated", truncated, flush=True)

llm = LLM(model=str(model), gpu_memory_utilization=args.mem, runner="pooling", convert="embed", dtype="bfloat16",
          max_model_len=MAX_TOKENS, enable_prefix_caching=True, max_num_seqs=256, max_num_batched_tokens=8192, seed=0,
          pooler_config=PoolerConfig(seq_pooling_type="LAST", use_activation=False))
t0 = time.perf_counter()
out = llm.embed(prompts, use_tqdm=False)
dt = time.perf_counter() - t0
h = torch.from_numpy(np.asarray([o.outputs.embedding for o in out], dtype=np.float32))
L = (h @ W.T).numpy()
assert np.isfinite(L).all()
s = {(opt, i): (l[0] - l[1]) for (opt, i), l in zip(order, L)}
with out_f.open("w") as f:
    for i in keep:
        m = meta[i]
        sk = np.array([s[(o, i)] for o in OPTIONS], dtype=np.float64)
        p = np.exp(sk - sk.max()); p /= p.sum()
        f.write(json.dumps({"review_id": m["review_id"], "record_id": m["record_id"], "label_abstract": m["label_abstract"],
                            "label_final": m["label_final"], **{f"p_{o}": float(p[j]) for j, o in enumerate(OPTIONS)},
                            **{f"yes_{o}": float(1 / (1 + np.exp(-sk[j]))) for j, o in enumerate(OPTIONS)}}) + "\n")
rec = {"model": str(model), "name": args.name, "split": "val", "records": len(keep), "prompts": len(prompts),
       "seconds": round(dt, 1), "records_per_s": round(len(keep) / dt, 1), "truncated": truncated,
       "readout_weight": key, "gpu": torch.cuda.get_device_name(0)}
with open(out_dir / "speed.jsonl", "a") as f:
    f.write(json.dumps(rec) + "\n")
print(json.dumps(rec), flush=True)
