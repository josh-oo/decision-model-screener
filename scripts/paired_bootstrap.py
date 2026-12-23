"""Paired bootstrap comparison of two systems over reviews, used by the report scripts (not by the paper's tests, which are
in release/screener/significance.py). Moved here from release/screener/metrics.py on 2026-12-23."""
import numpy as np
import pandas as pd


def paired(a: pd.DataFrame, b: pd.DataFrame, draws: int = 10_000) -> pd.DataFrame:
    """A - B per review (each a per_review frame, already averaged over seeds), 95% bootstrap CI over reviews and a
    two-sided bootstrap p-value from the same draws (2 x the smaller share of resampled means on either side of 0)."""
    rows = []
    for (level, metric), ga in a.groupby(["level", "metric"]):
        rng = np.random.default_rng(0)
        gb = b[(b.level == level) & (b.metric == metric)].set_index("review_id").value
        d = (ga.set_index("review_id").value - gb).dropna().values
        means = rng.choice(d, (draws, len(d))).mean(1)
        lo, hi = np.percentile(means, [2.5, 97.5])
        p = min(1.0, 2 * (min((means <= 0).sum(), (means >= 0).sum()) + 1) / (draws + 1))
        rows.append({"level": level, "metric": metric, "A": ga.value.mean(), "B": gb.mean(), "A-B": d.mean(),
                     "CI low": lo, "CI high": hi, "A>B": f"{(d > 0).sum()}/{len(d)}", "p": p})
    out = pd.DataFrame(rows).set_index(["level", "metric"])
    return out.round({c: 1 for c in ("A", "B", "A-B", "CI low", "CI high")}).round({"p": 4})
