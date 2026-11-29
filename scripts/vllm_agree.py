"""Agreement of vLLM scores with the training-time PyTorch val scores (fp32 readout) of the same run.

  .venv/bin/python scripts/vllm_agree.py RUNS_DIR RUN [vllm subdir, default vllm]

Prints Spearman, mean/max |Δp|, distinct p values (ties: bf16 logits give few distinct values, FINDINGS entry 22) and
val metrics of both at both label levels.
"""
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "release"))
from screener.metrics import summary  # noqa: E402

runs, run = Path(sys.argv[1]), sys.argv[2]
sub = sys.argv[3] if len(sys.argv) > 3 else "vllm"
pt = pd.read_json(sorted((runs / run / "val_scores").glob("step-*.jsonl"))[-1], lines=True)
vl = pd.read_json(runs / run / sub / "val_scores.jsonl", lines=True)
m = pt.merge(vl[["review_id", "record_id", "p"]], on=["review_id", "record_id"], suffixes=("", "_vllm"))
assert len(m) == len(vl), (len(m), len(vl))
d = (m.p - m.p_vllm).abs()
print(f"records {len(m)} | Spearman {m.p.rank().corr(m.p_vllm.rank()):.5f} | mean |dp| {d.mean():.4f} | max |dp| {d.max():.4f}")
print(f"distinct p: PyTorch {m.p.nunique()}, vLLM {m.p_vllm.nunique()}; records in a tie within their review: "
      f"PyTorch {m.duplicated(['review_id', 'p'], keep=False).sum()}, vLLM {m.duplicated(['review_id', 'p_vllm'], keep=False).sum()}")
pd.set_option("display.width", 200)
print(pd.concat({"PyTorch": summary(m), "vLLM": summary(m.assign(p=m.p_vllm))}))
