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


def ranked(scores: pd.DataFrame) -> pd.DataFrame:
    """Records by p, best first. Records with the same p: lower PMID (the number in record_id) first."""
    number = scores.record_id.str.extract(r"(\d+)$")[0].astype(int)
    return scores.iloc[np.lexsort((number, -scores.p))]


def per_review(scores: pd.DataFrame) -> pd.DataFrame:
    """scores: review_id, record_id, p, label_abstract, label_final. Percent."""
    out = []
    for level in LEVELS:
        for rid, g in scores.groupby("review_id"):
            m = ranked_metrics(ranked(g)[f"label_{level}"].astype(int))
            if m:
                out += [{"level": level, "review_id": rid, "metric": k, "value": v * 100} for k, v in m.items()]
    return pd.DataFrame(out)


def summary(scores: pd.DataFrame) -> pd.DataFrame:
    return per_review(scores).pivot_table(index="level", columns="metric", values="value").loc[list(LEVELS),
                                                                                              list(METRICS)].round(1)


def sign_sums(d):
    """Sums of d under all 2^n sign flips."""
    sums = np.zeros(1)
    for x in d:
        sums = np.concatenate([sums - x, sums + x])
    return sums


def randomization_p(d):
    """Exact two-sided paired randomization test: share of all 2^n sign flips of the per-review differences whose mean
    is at least as far from 0 as the observed mean. The flips are counted by meeting in the middle: every sum of the
    first half of the reviews against the sorted sums of the second half (n = 31: 2^15 and 2^16 sums, not 2^31)."""
    d = np.asarray(d, float)
    n = len(d)
    obs = abs(d.sum()) - 1e-9 * n   # tolerance: sums equal up to rounding count as ties
    if obs <= 0:
        return 1.0
    left, right = sign_sums(d[:n // 2]), np.sort(sign_sums(d[n // 2:]))
    above = len(right) - np.searchsorted(right, obs - left, side="left")   # left + right >= obs
    below = np.searchsorted(right, -obs - left, side="right")              # left + right <= -obs
    return int(above.sum() + below.sum()) / 2 ** n


def bootstrap_ci(d, draws=10_000):
    """95% percentile bootstrap confidence interval of the mean per-review difference (reviews resampled)."""
    d = np.asarray(d, float)
    return np.percentile(np.random.default_rng(0).choice(d, (draws, len(d))).mean(1), [2.5, 97.5])


def holm(pv):
    """Holm-adjusted p-values (step-down, monotone, capped at 1)."""
    order = pv.sort_values().index
    adj, run = {}, 0.0
    for i, k in enumerate(order):
        run = max(run, min(1.0, (len(pv) - i) * pv[k]))
        adj[k] = run
    return pd.Series(adj)[pv.index]
