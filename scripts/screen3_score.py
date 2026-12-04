"""Screening as a three-option question (user, 2026-12-03): include / unclear (full text needed) / exclude, asked to the
existing frozen decision models, no training. Val only (17 reviews); test only once a configuration is frozen.

  ~/.venvs/vllm/bin/python scripts/screen3_score.py RUN [--split val] [--reviews R ...] [--tag _pilot]

Same rows as the binary benchmark (data/release/rows/benchmark/<split>.jsonl): state = the review's criteria
(unchanged, the trained input order), question = one Choice instead of the noul statement; the record goes into the
instructions exactly as in the binary row ("Record:\n{json}"), followed by the question sentence. Option texts (OPTIONS)
fixed before any scoring by the screening triage (include / unclear / exclude: at title/abstract screening, records whose
eligibility the abstract cannot settle go to full text), so that the CLEF TAR label pairs map onto them: content-level
include -> include; abstract-level include excluded after full text -> unclear; abstract-level exclude -> exclude.
Readout as scripts/score_trec_ct.py: last hidden state, fp32 logits of the option slots, softmax over the three.
Writes runs/screen3/<RUN><tag>/<split>_scores.jsonl (review_id, record_id, label_abstract, label_final, p_include,
p_unclear, p_exclude) and speed.jsonl. Never drops a record; a split with scores is skipped.
"""
import argparse, json, sys, time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data/release/rows/benchmark"
MAX_TOKENS = 8192
OPTIONS = {"include": "The record meets all inclusion criteria and none of the exclusion criteria.",
           "unclear": "The record may meet the criteria, but its title and abstract do not give enough information to "
                      "decide; the full text is needed.",
           "exclude": "The record does not meet the inclusion criteria, or it meets an exclusion criterion."}
QUESTION = "Which of the options describes this record for this systematic review?"

ap = argparse.ArgumentParser()
ap.add_argument("run")
ap.add_argument("--split", default="val", choices=["val"])  # test: only after the configuration is frozen
ap.add_argument("--reviews", nargs="*")
ap.add_argument("--tag", default="")
ap.add_argument("--mem", type=float, default=0.9)
args = ap.parse_args()

out_dir = ROOT / "runs/screen3" / f"{args.run}{args.tag}"
out_dir.mkdir(parents=True, exist_ok=True)
out_f = out_dir / f"{args.split}_scores.jsonl"
if out_f.exists():
    print("scores exist, skipped:", out_f)
    sys.exit(0)

rows = [json.loads(l) for l in open(DATA / f"{args.split}.jsonl")]
meta = [json.loads(l) for l in open(DATA / f"{args.split}.meta.jsonl")]
keep = [i for i, m in enumerate(meta) if not args.reviews or m["review_id"] in args.reviews]


def choice_row(r):
    rec = "Record:\n" + r["question"]["instructions"].split("Record:\n", 1)[1]
    return {"id": r["id"], "source": r["source"], "task": r["task"], "state": r["state"],
            "question": {"type": "choice", "instructions": f"{rec}\n\n{QUESTION}", "criteria": OPTIONS},
            "target": {"exclude": 1.0}}


sys.path.insert(0, str(ROOT / "release"))
import numpy as np  # noqa: E402
import torch  # noqa: E402
from safetensors import safe_open  # noqa: E402
from screener import data  # noqa: E402,F401  (puts ONEJEV on sys.path)
from train import common  # noqa: E402
from vllm import LLM  # noqa: E402
from vllm.config import PoolerConfig  # noqa: E402

model = ROOT / "runs/final" / args.run / "merged" / "adapter"
renderer = common.load_bundle(str(model), load_model=False)
probe = common.render_example(choice_row(rows[0]), renderer.render_prompt, 0)
labels = probe.labels
assert sorted(labels) == sorted(OPTIONS), labels
ids = renderer.slot_ids[:len(labels)]
index = model / "model.safetensors.index.json"
files = (json.loads(index.read_text())["weight_map"] if index.exists()
         else {k: "model.safetensors" for k in safe_open(str(model / "model.safetensors"), "pt").keys()})
key = next((k for k in files if k.endswith("lm_head.weight")), None) or next(k for k in files if k.endswith("embed_tokens.weight"))
with safe_open(str(model / files[key]), "pt") as f:
    W = f.get_tensor(key)[ids].float()

prompts, truncated = [], 0
for i in keep:
    ex = common.render_example(choice_row(rows[i]), renderer.render_prompt, 0)
    assert ex.labels == labels
    t = renderer.encode(ex.prompt)
    if len(t) > MAX_TOKENS:   # never seen on the binary rows; fail loudly rather than cut silently
        truncated += 1
        raise SystemExit(f"prompt over {MAX_TOKENS} tokens: {rows[i]['id']} ({len(t)})")
    prompts.append({"prompt_token_ids": t})
print(renderer.tokenizer.decode(prompts[0]["prompt_token_ids"]), flush=True)
print("labels", labels, "readout", key, flush=True)

llm = LLM(model=str(model), gpu_memory_utilization=args.mem, runner="pooling", convert="embed", dtype="bfloat16",
          max_model_len=MAX_TOKENS, enable_prefix_caching=True, mamba_ssm_cache_dtype="bfloat16", max_num_seqs=256,
          max_num_batched_tokens=8192, seed=0, pooler_config=PoolerConfig(seq_pooling_type="LAST", use_activation=False))
t0 = time.perf_counter()
out = llm.embed(prompts, use_tqdm=False)
dt = time.perf_counter() - t0
h = torch.from_numpy(np.asarray([o.outputs.embedding for o in out], dtype=np.float32))
P = torch.softmax(h @ W.T, -1).numpy()
assert np.isfinite(P).all()
with out_f.open("w") as f:
    for i, p in zip(keep, P):
        m = meta[i]
        f.write(json.dumps({"review_id": m["review_id"], "record_id": m["record_id"], "label_abstract": m["label_abstract"],
                            "label_final": m["label_final"], **{f"p_{l}": float(p[j]) for j, l in enumerate(labels)}}) + "\n")
rec = {"run": args.run, "split": args.split, "records": len(keep), "seconds": round(dt, 1),
       "records_per_s": round(len(keep) / dt, 1), "truncated": truncated, "labels": labels, "readout_weight": key,
       "gpu": torch.cuda.get_device_name(0)}
with open(out_dir / "speed.jsonl", "a") as f:
    f.write(json.dumps(rec) + "\n")
print(json.dumps(rec), flush=True)
