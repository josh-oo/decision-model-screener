"""Recall after reading the top x% of every ranking, PicoJev against LGAR and Jev, abstract-level labels, 31 test reviews.
Checks that WSS@95% is a fair proxy: that the better system also covers more includes when the reviewer stops earlier.
Cached scores, nothing is re-scored; tie rule of FINDINGS 98. The 0.8B is the mean over its 3 seeds.

  .venv/bin/python scripts/recall_by_depth.py   -> results/test_all/recall_by_depth.csv
"""
import contextlib
import io
import math
import runpy
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, "release")
from screener.metrics import bootstrap_ci, ranked  # noqa: E402

with contextlib.redirect_stdout(io.StringIO()):
    base = runpy.run_path("scripts/baseline_per_review.py")["systems"]
RUN = "runs/final/{}_cochrane_lr0.0001_dta_cont_seed{}/vllm/{}_scores.jsonl"
load = lambda size, seed: pd.concat(pd.read_json(RUN.format(size, seed, s), lines=True) for s in ("test", "test_other"))
sets = {"PicoJev-0.8B": [load("0.8B", s) for s in (1, 2, 3)], "PicoJev-4B": [load("4B", 1)], "PicoJev-9B": [load("9B", 1)],
        "LGAR": [base["LGAR (API)"]], "Jev": [base["Jev (API)"]]}
DEPTHS = (5, 10, 15, 20, 25, 30, 40, 50)


def recalls(df):
    df = ranked(df)
    out = {}
    for rid, g in df.groupby("review_id", sort=True):
        y = g.label_abstract.values
        out[rid] = [100 * y[:math.ceil(round(x * len(y) / 100, 6))].sum() / y.sum() for x in DEPTHS]
        n95 = np.searchsorted(y.cumsum(), math.ceil(round(0.95 * y.sum(), 6))) + 1
        out[rid].append(100 * n95 / len(y))
    return pd.DataFrame(out, index=[*DEPTHS, "read@95"]).T


rec = {k: sum(recalls(d) for d in v) / len(v) for k, v in sets.items()}
rows = pd.DataFrame({k: v.mean() for k, v in rec.items()}).T
print(rows.round(1).to_string())
rows.round(2).to_csv("results/test_all/recall_by_depth.csv", index_label="system")
for m in ("PicoJev-0.8B", "PicoJev-4B", "PicoJev-9B"):
    for b in ("LGAR", "Jev"):
        d = rec[m] - rec[b]
        print(m, "-", b, "; ".join(f"{c}: {d[c].mean():+.1f} {np.round(bootstrap_ci(d[c].values), 1)}" for c in d))
