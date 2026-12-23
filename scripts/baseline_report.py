"""Metrics of the zero-shot Qwen baselines (scripts/score_baseline_vllm.py, runs/baselines/<name>/vllm/) on val (17)
and the full test set (31 = test + test_other), with the same metric code as our models (screener.metrics.per_review,
ties by record_id), next to our fine-tuned and untrained models (results/base/per_review.csv). Speed: mean over
reviews of the per-review records/s (as the paper). Paired: fine-tuned 0.8B minus each baseline, 95% bootstrap CI.

  .venv/bin/python scripts/baseline_report.py   -> results/baselines_qwen/{per_review.csv,report.md}
"""
import json, sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "release"))
from paired_bootstrap import paired  # noqa: E402
from screener.metrics import per_review  # noqa: E402

OUT = ROOT / "results/baselines_qwen"
OUT.mkdir(parents=True, exist_ok=True)
SPLITS = {"val": ["val"], "test (31)": ["test", "test_other"]}

per, speed = [], {}
for d in sorted((ROOT / "runs/baselines").glob("*/vllm")):
    name = d.parent.name
    for split in ("val", "test", "test_other"):
        f = d / f"{split}_scores.jsonl"
        if f.exists():
            per.append(per_review(pd.read_json(f, lines=True)).assign(system=name, split=split))
    sp = pd.read_json(d / "speed_reviews.jsonl", lines=True)
    for k, s in SPLITS.items():
        speed.setdefault(k, {})[name] = round(float(sp[sp.split.isin(s)].records_per_s.mean()), 1)
per = pd.concat(per)
per.to_csv(OUT / "per_review.csv", index=False)
ours = pd.read_csv(ROOT / "results/base/per_review.csv")
ours["system"] = ours.system.str.replace("base ", "untrained ")
allp = pd.concat([ours, per])
allp["level"] = allp.level.replace({"final": "content"})

md = ["# Zero-shot Qwen baselines", "", "Written by scripts/baseline_report.py. Macro over reviews.", ""]
for k, s in SPLITS.items():
    sub = allp[allp.split.isin(s)]
    t = sub.pivot_table(index="system", columns=["level", "metric"], values="value").round(1)
    t = t.loc[:, [(l, m) for l in ("abstract", "content") for m in ("MAP", "TNR@95%", "WSS@95%")]]
    t[("", "rec/s")] = pd.Series(speed[k])
    md += [f"## {k}", "", t.to_markdown(), ""]
    a = sub[sub.system == "fine-tuned 0.8B"]
    rows = []
    for name in sorted(per.system.unique()):
        pr = paired(a, sub[sub.system == name]).reset_index()
        rows.append(pr[pr.metric.isin(["MAP", "TNR@95%"])].assign(B_system=name))
    md += [f"Fine-tuned 0.8B minus baseline ({k}):", "", pd.concat(rows).to_markdown(index=False), ""]
(OUT / "report.md").write_text("\n".join(md))
print("\n".join(md))
