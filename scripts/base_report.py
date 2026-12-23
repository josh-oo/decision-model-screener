"""Untrained base models (OneJev 1.0, no fine-tuning; runs/score-base.sh) next to the final fine-tuned models, scored
with the same vLLM scorer: val (17), test (20 Intervention) and test_other (11). Base models: one frozen run each, test
scored once. Fine-tuned 0.8B: mean over seeds 1-3 of the per-review values; 4B and 9B: seed 1.
Metrics: release/screener/metrics.py (ties by record_id), abstract and content level, macro over reviews.
Speed: mean over reviews of the per-review records per second (runs/final/<run>/vllm/speed_reviews.jsonl).
Paired: fine-tuned minus base per review, 95% bootstrap CI over reviews (paired_bootstrap.paired).

  .venv/bin/python scripts/base_report.py   -> results/base/{summary.csv,paired.csv,per_review.csv,speed.json,report.md}
"""
import json, sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "release"))
from paired_bootstrap import paired  # noqa: E402
from screener.metrics import per_review  # noqa: E402

RUNS = ROOT / "runs/final"
OUT = ROOT / "results/base"
OUT.mkdir(parents=True, exist_ok=True)
SPLITS = ("val", "test", "test_other")
SYSTEMS = {f"base {s}": [f"base_{s}_seed0"] for s in ("0.8B", "4B", "9B")}
# Continued-adapter recipe since 2026-11-30 (user, FINDINGS 45/46); before: <size>_cochrane_lr0.0001_dta_seed<s>
SYSTEMS |= {"fine-tuned 0.8B": [f"0.8B_cochrane_lr0.0001_dta_cont_seed{i}" for i in (1, 2, 3)],
            "fine-tuned 4B": ["4B_cochrane_lr0.0001_dta_cont_seed1"], "fine-tuned 9B": ["9B_cochrane_lr0.0001_dta_cont_seed1"]}
# Review title + criteria as input, 0.8B (user, 2026-12-03: extra row of the main table; title ablation of all sizes in
# the appendix). Same recipe and seeds, trained and scored on data/release_title; runs in runs/title.
TITLE = "fine-tuned 0.8B + review title"
SYSTEMS[TITLE] = [f"0.8B_cochrane_lr0.0001_dta_cont_seed{i}" for i in (1, 2, 3)]
ROOTS = {TITLE: ROOT / "runs/title"}
# Speed of the title row from the clean back-to-back timing (runs/timing-title.sh, vllm_timing/), once all 3 seeds have it:
# its 2026-12-02 test timings ran next to the 4B scoring (FINDINGS 61). Scores always from vllm/.
SPEED_SUB = {TITLE: "vllm_timing"}

per, speed = [], {}
for name, runs in SYSTEMS.items():
    for split in SPLITS:
        rdir = ROOTS.get(name, RUNS)
        frames = [per_review(pd.read_json(rdir / r / "vllm" / f"{split}_scores.jsonl", lines=True)) for r in runs]
        pr = pd.concat(frames).groupby(["level", "review_id", "metric"], as_index=False).value.mean()
        per.append(pr.assign(system=name, split=split))
        sub = SPEED_SUB.get(name, "vllm")
        if not all((rdir / r / sub / f"{split}_scores.jsonl").exists() for r in runs):   # timing run: test splits only
            sub = "vllm"
        sp = pd.concat([pd.read_json(rdir / r / sub / "speed_reviews.jsonl", lines=True) for r in runs])
        speed.setdefault(split, {})[name] = round(float(sp[sp.split == split].records_per_s.mean()), 1)
per = pd.concat(per)
per.to_csv(OUT / "per_review.csv", index=False)
(OUT / "speed.json").write_text(json.dumps(speed, indent=1))

summ = per.pivot_table(index=["split", "system"], columns=["level", "metric"], values="value").round(1)
summ.to_csv(OUT / "summary.csv")
rows = []
for split in SPLITS:
    for s in ("0.8B", "4B", "9B"):
        a = per[(per.system == f"fine-tuned {s}") & (per.split == split)]
        b = per[(per.system == f"base {s}") & (per.split == split)]
        rows.append(paired(a, b).reset_index().assign(split=split, size=s))
pairs = pd.concat(rows)
pairs.to_csv(OUT / "paired.csv", index=False)

with open(OUT / "report.md", "w") as f:
    f.write("# Untrained base vs fine-tuned (vLLM, same records)\n\nFine-tuned 0.8B = mean of 3 seeds; 4B, 9B = seed 1. "
            "Base = OneJev 1.0 without fine-tuning, one frozen run.\n")
    for split in SPLITS:
        t = summ.loc[split]
        t.columns = [f"{m} {'abs' if lvl == 'abstract' else 'content'}" for lvl, m in t.columns]
        t.insert(0, "rec/s", [speed[split][n] for n in t.index])
        f.write(f"\n## {split}\n\n{t.to_markdown()}\n")
        p = pairs[(pairs.split == split) & (pairs.metric.isin(["MAP", "TNR@95%"]))]
        f.write(f"\nFine-tuned minus base (95% bootstrap CI over reviews):\n\n"
                f"{p[['size', 'level', 'metric', 'A', 'B', 'A-B', 'CI low', 'CI high', 'A>B']].to_markdown(index=False)}\n")
print((OUT / "report.md").read_text())
