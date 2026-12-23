"""Metrics on the SYNERGY+ test split (runs/synergy-test.sh) for every run with scores so far.

Labels: final = post-full-text (all 23 reviews); abstract = title/abstract (only the 12 reviews that have them).
Fine-tuned 0.8B: mean over seeds 1-3 of the per-review values. Two record sets: all records, and without the 751
records that are training papers of the final models (meta "leak" >= 0; scripts/synergy_test_rows.py).
Paired: fine-tuned minus untrained, same size, 95% bootstrap CI over reviews (paired_bootstrap.paired).

  .venv/bin/python scripts/synergy_test_report.py   -> results/synergy_test/{per_review.csv,summary.csv,paired.csv,report.md}
"""
import json, sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "release"))
from paired_bootstrap import paired  # noqa: E402
from screener.metrics import METRICS, per_review  # noqa: E402

RUNS, OUT = ROOT / "runs/final", ROOT / "results/synergy_test"
SYSTEMS = {"base 0.8B": ["base_0.8B_seed0"], "fine-tuned 0.8B": [f"0.8B_cochrane_lr0.0001_dta_cont_seed{s}" for s in (1, 2, 3)],
           "base 4B": ["base_4B_seed0"], "fine-tuned 4B": ["4B_cochrane_lr0.0001_dta_cont_seed1"],
           "base 9B": ["base_9B_seed0"], "fine-tuned 9B": ["9B_cochrane_lr0.0001_dta_cont_seed1"]}
meta = pd.read_json(ROOT / "data/synergy_test/rows/benchmark/synergy_test.meta.jsonl", lines=True)
leak = meta.set_index(["review_id", "record_id"]).leak


def review_metrics(s):
    out = []
    for level in ("abstract", "final"):
        # abstract labels only where the review has them; per_review reads both columns, so fill both with this level
        sub = s[s[f"label_{level}"].notna()]
        pr = per_review(sub.assign(label_abstract=sub[f"label_{level}"], label_final=sub[f"label_{level}"]))
        out.append(pr[pr.level == "final"].assign(level=level))
    return pd.concat(out)


per, speed = [], {}
for name, runs in SYSTEMS.items():
    files = [RUNS / r / "vllm_synergy" / "synergy_test_scores.jsonl" for r in runs]
    if not all(f.exists() for f in files):
        continue
    for records in ("all", "no training papers"):
        frames = []
        for f in files:
            s = pd.read_json(f, lines=True, dtype={"record_id": str})
            if records != "all":
                s = s[leak.loc[list(zip(s.review_id, s.record_id))].values < 0]
            frames.append(review_metrics(s))
        pr = pd.concat(frames).groupby(["level", "review_id", "metric"], as_index=False).value.mean()
        per.append(pr.assign(system=name, records=records))
    sp = pd.concat([pd.read_json(RUNS / r / "vllm_synergy" / "speed_reviews.jsonl", lines=True) for r in runs])
    speed[name] = round(float(sp.records_per_s.mean()), 1)
per = pd.concat(per)
OUT.mkdir(parents=True, exist_ok=True)
per.to_csv(OUT / "per_review.csv", index=False)
summ = per.pivot_table(index=["records", "system"], columns=["level", "metric"], values="value").round(1)
summ = summ[[(l, m) for l in ("abstract", "final") for m in METRICS]]
summ.to_csv(OUT / "summary.csv")
pairs = []
for size in ("0.8B", "4B", "9B"):
    a, b = f"fine-tuned {size}", f"base {size}"
    for records in ("all", "no training papers"):
        sel = lambda n: per[(per.system == n) & (per.records == records)].drop(columns=["system", "records"])
        if (per.system == a).any() and (per.system == b).any():
            pairs.append(paired(sel(a), sel(b)).reset_index().assign(size=size, records=records))
pairs = pd.concat(pairs) if pairs else pd.DataFrame()
pairs.to_csv(OUT / "paired.csv", index=False)
with open(OUT / "report.md", "w") as f:
    f.write("# SYNERGY+ test split (23 reviews; abstract labels: 12 reviews; final labels: 23)\n\n")
    f.write(f"Records per second (mean over reviews): {json.dumps(speed)}\n")
    for records in summ.index.get_level_values(0).unique():
        t = summ.loc[records].copy()
        t.columns = [f"{m} {'abs' if l == 'abstract' else 'final'}" for l, m in t.columns]
        f.write(f"\n## Records: {records}\n\n{t.to_markdown()}\n")
    if len(pairs):
        p = pairs[pairs.metric.isin(["MAP", "TNR@95%"])]
        f.write("\nFine-tuned minus untrained (95% bootstrap CI over reviews):\n\n"
                f"{p[['size', 'records', 'level', 'metric', 'A', 'B', 'A-B', 'CI low', 'CI high', 'A>B']].to_markdown(index=False)}\n")
print((OUT / "report.md").read_text())
