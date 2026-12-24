"""Fixed score threshold against a fixed reading depth (top x% of every review), both set on the 17 val reviews so that
the val reviews keep 95% of their abstract-level includes on average. PicoJev-9B, cached scores, 31 test reviews.
Nothing is re-scored. Ties: lower PMID first (FINDINGS 98).

  .venv/bin/python scripts/fixed_depth.py   -> results/test_all/fixed_depth.csv
"""
import math

import numpy as np
import pandas as pd

RUN = "runs/final/9B_cochrane_lr0.0001_dta_cont_seed1/vllm"
THR = pd.read_csv("results/test_all/fixed_threshold.csv").set_index("model").threshold["9B"]


def load(*splits):
    df = pd.concat([pd.read_json(f"{RUN}/{s}_scores.jsonl", lines=True) for s in splits])
    df["pmid"] = df.record_id.str.split(":").str[1].astype(int)
    df = df.sort_values(["p", "pmid"], ascending=[False, True])
    return [g for _, g in df.groupby("review_id")]


def recall(reviews, n_read, label):
    return np.array([g[label].values[:n].sum() / g[label].sum() for g, n in zip(reviews, n_read) if g[label].sum()])


def top(reviews, x):
    return [math.ceil(round(x * len(g), 6)) for g in reviews]


val, test = load("val"), load("test", "test_other")
assert (len(val), len(test), sum(map(len, test))) == (17, 31, 82_421)
depth = next(x / 100 for x in range(1, 101) if recall(val, top(val, x / 100), "label_abstract").mean() >= 0.95)

oracle = [int(np.searchsorted(g.label_abstract.cumsum(), math.ceil(round(0.95 * g.label_abstract.sum(), 6))) + 1) for g in test]
rules = {"oracle 95% recall": oracle, f"threshold {THR}": [int((g.p >= THR).sum()) for g in test],
         f"top {depth:.0%} (val)": top(test, depth)}
rules |= {f"top {x}%": top(test, x / 100) for x in (10, 20, 30, 40, 50)}
rows = []
for name, n in rules.items():
    share = np.array([k / len(g) for k, g in zip(n, test)])
    row = {"rule": name, "read_mean": 100 * share.mean(), "read_min": 100 * share.min(), "read_max": 100 * share.max()}
    for level, col in (("abs", "label_abstract"), ("content", "label_final")):
        r = recall(test, n, col)
        row |= {f"recall_{level}": 100 * r.mean(), f"worst_{level}": 100 * r.min(), f"below95_{level}": int((r < 0.95).sum()),
                f"reviews_{level}": len(r)}
        row[f"missed_{level}"] = sum(int(g[col].values[k:].sum()) for k, g in zip(n, test))
    rows.append(row)
out = pd.DataFrame(rows).round(1)
out.to_csv("results/test_all/fixed_depth.csv", index=False)
print(out.to_string())
