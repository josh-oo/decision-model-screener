"""Ranking metrics as in LGAR, per review, at CLEF TAR abstract level and content level ("final")."""
import math

import numpy as np
import pandas as pd

LEVELS = ("abstract", "final")
METRICS = ("MAP", "WSS@95%", "TNR@95%", "R@10%")


def ranked_metrics(y) -> dict | None:
    """y: 0/1 labels in ranked order, best first. None for a review without includes."""
    y = np.asarray(y)
    n, pos = len(y), int(y.sum())
    if pos == 0:
        return None
    hits = np.cumsum(y)
    read = int(np.argmax(hits >= math.ceil(0.95 * pos))) + 1
    return {"MAP": float((hits / np.arange(1, n + 1) * y).sum() / pos),
            "WSS@95%": (n - read) / n - 0.05,
            "TNR@95%": ((n - read) - (pos - hits[read - 1])) / (n - pos),
            "R@10%": hits[math.ceil(n * 0.1) - 1] / pos}


def per_review(scores: pd.DataFrame) -> pd.DataFrame:
    """scores: review_id, record_id, p, label_abstract, label_final. Ranking by p, ties by record_id. Percent."""
    out = []
    for level in LEVELS:
        for rid, g in scores.groupby("review_id"):
            m = ranked_metrics(g.sort_values(["p", "record_id"], ascending=[False, True])[f"label_{level}"].astype(int))
            if m:
                out += [{"level": level, "review_id": rid, "metric": k, "value": v * 100} for k, v in m.items()]
    return pd.DataFrame(out)


def summary(scores: pd.DataFrame) -> pd.DataFrame:
    return per_review(scores).pivot_table(index="level", columns="metric", values="value").loc[list(LEVELS),
                                                                                              list(METRICS)].round(1)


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


def randomization_p(d, draws=100_000):
    """Two-sided paired randomization test: share of sign flips of the per-review differences whose mean is at least
    as far from 0 as the observed mean. Exact (all 2^n flips) for n <= 16, else Monte Carlo with the observed flip
    counted. Valid for any n: with 1 or 2 reviews it cannot fall below 1 or 0.5."""
    d = np.asarray(d, float)
    n, obs = len(d), abs(d.mean()) - 1e-9
    if n <= 16:
        signs = 1 - 2 * ((np.arange(2 ** n)[:, None] >> np.arange(n)) & 1)
        return float((np.abs((signs * d).mean(1)) >= obs).mean())
    signs = np.random.default_rng(0).choice([-1, 1], (draws, n))
    return float(((np.abs((signs * d).mean(1)) >= obs).sum() + 1) / (draws + 1))


def holm(pv):
    """Holm-adjusted p-values (step-down, monotone, capped at 1)."""
    order = pv.sort_values().index
    adj, run = {}, 0.0
    for i, k in enumerate(order):
        run = max(run, min(1.0, (len(pv) - i) * pv[k]))
        adj[k] = run
    return pd.Series(adj)[pv.index]
