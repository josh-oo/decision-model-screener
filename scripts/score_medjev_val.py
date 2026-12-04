"""Zero-shot screening with the official MedJev 0.8B as released (user, 2026-12-01): val reviews only.

  .venv/bin/python scripts/score_medjev_val.py [--limit N] [--tag T] [--split val]

Model: junma/MedJev-Qwen3.5-0.8B @ e2eb4054 (LoRA + pointer head, clinical-variable extraction; data/models/medjev/)
on Qwen/Qwen3.5-0.8B-Base @ dc7cdfe2 (data/models/Qwen3.5-0.8B-Base); code: JunMa11/MedJev @ e057fa67
(external/MedJev, its own encode / pointer readout). head.pt is loaded with weights_only=True (no pickle code).
Input: our screening rows unchanged (state = review criteria, Noul question = inclusion statement + record), converted
with MedJev's own to_record (System One request shape, the same one our rows use); p = p(yes) of the Noul.
MedJev was trained with states <= 2,048 tokens and state + question <= 2,560: the state is cut from the end at 2,048
(MedJev's rule) and longer questions are allowed (max_branch raised to 8,192) so that no record is dropped; both
counts are written to speed.jsonl. bf16, merged LoRA (MedJev's serving default).
Writes runs/final/medjev_0.8B<tag>/vllm/<split>_scores.jsonl (same format as scripts/score_vllm.py, so that
scripts/compare_run_sets.py --scores vllm reads it) and speed.jsonl.
"""
import argparse, json, sys, time
from pathlib import Path

import torch

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "external/MedJev"))
from medjev.api import Request, to_record  # noqa: E402
from medjev.model import DecisionModel, MAX_STATE  # noqa: E402

BASE = ROOT / "data/models/Qwen3.5-0.8B-Base"
ADAPTER = ROOT / "data/models/medjev/junma__MedJev-Qwen3.5-0.8B"

ap = argparse.ArgumentParser()
ap.add_argument("--split", default="val")
ap.add_argument("--limit", type=int, default=0)
ap.add_argument("--tag", default="")
ap.add_argument("--batch", type=int, default=16)
args = ap.parse_args()
assert args.split == "val", "test reviews are scored only by frozen models chosen on val (AGENTS.md)"
out = ROOT / f"runs/final/medjev_0.8B{args.tag}/vllm"
out.mkdir(parents=True, exist_ok=True)

from transformers import AutoTokenizer  # noqa: E402
from peft import PeftModel  # noqa: E402

meta = torch.load(ADAPTER / "head.pt", map_location="cpu", weights_only=True)
tok = AutoTokenizer.from_pretrained(BASE)
m = DecisionModel(str(BASE), tok, "cuda", lora=None, head_dim=meta.get("head_dim", 256), dtype=torch.float32)
m.lm = PeftModel.from_pretrained(m.lm, str(ADAPTER)).to("cuda").merge_and_unload().to(torch.bfloat16)
m.head.load_state_dict(meta["head"])   # head stays fp32, as MedJev checkpoint.py
m.eval()
max_state = meta.get("max_state", MAX_STATE)

rows = [json.loads(l) for l in open(ROOT / f"data/release/rows/benchmark/{args.split}.jsonl")]
metas = [json.loads(l) for l in open(ROOT / f"data/release/rows/benchmark/{args.split}.meta.jsonl")]
if args.limit:
    rows, metas = rows[:args.limit], metas[:args.limit]
encs, cut, long_branch = [], 0, 0
for r in rows:
    rec, qmeta = to_record(Request(state=r["state"], questions={"q": r["question"]}))
    assert qmeta[0]["type"] == "noul"
    e = m.encode(tok, rec, max_state=max_state, max_branch=8192)
    cut += e["state_truncated"]
    long_branch += len(e["ids"]) > 2560
    encs.append(e)
if rows:
    print(tok.decode(encs[0]["ids"]), flush=True)

order = sorted(range(len(encs)), key=lambda i: len(encs[i]["ids"]))
p = [None] * len(encs)
t0 = time.perf_counter()
with torch.no_grad():
    for b in range(0, len(order), args.batch):
        idx = order[b:b + args.batch]
        logits = m.forward_batch([encs[i] for i in idx])
        for i, z in zip(idx, logits):
            p[i] = torch.softmax(z[0].float(), -1)[1].item()   # options [no, yes]
torch.cuda.synchronize()
dt = time.perf_counter() - t0
assert all(x is not None and 0 <= x <= 1 for x in p)
with open(out / f"{args.split}_scores.jsonl", "w") as f:
    for mt, x in zip(metas, p):
        f.write(json.dumps({"review_id": mt["review_id"], "record_id": mt["record_id"], "p": x,
                            "label_abstract": mt["label_abstract"], "label_final": mt["label_final"]}) + "\n")
rec = {"split": args.split, "records": len(rows), "state_cut_at_2048": cut, "longer_than_2560": long_branch,
       "seconds": round(dt, 1), "records_per_s": round(len(rows) / dt, 1), "batch": args.batch,
       "base": "Qwen/Qwen3.5-0.8B-Base@dc7cdfe2", "adapter": "junma/MedJev-Qwen3.5-0.8B@e2eb4054",
       "code": "JunMa11/MedJev@e057fa67", "dtype": "bfloat16", "gpu": torch.cuda.get_device_name(0)}
with open(out / "speed.jsonl", "a") as f:
    f.write(json.dumps(rec) + "\n")
print(json.dumps(rec))
