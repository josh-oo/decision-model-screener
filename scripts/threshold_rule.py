"""Threshold rule of the paper (paper/NOTES.md 2026-12-09, replaces the pooled rule of 2026-11-29): the highest score
at which the validation reviews keep, on average, 95% of their abstract-level includes (macro sensitivity, the
sensitivity the paper reports). Includes a search did not retrieve enter as -inf (never kept).
"""
import numpy as np


def macro_threshold(per_review, target=0.95):
    """per_review: iterable of include-score lists, one per review (reviews without includes are skipped).
    Returns the highest finite include score t with mean_r (share of review r's includes with score >= t) >= target."""
    revs = [np.sort(np.asarray(p, dtype=float)) for p in per_review if len(p)]
    cand = np.unique(np.concatenate([r[np.isfinite(r)] for r in revs]))[::-1]
    for t in cand:
        if np.mean([(len(r) - np.searchsorted(r, t, side="left")) / len(r) for r in revs]) >= target - 1e-12:
            return float(t)
    return float(cand[-1])


def macro_threshold_df(inc, col="p", by="review_id", target=0.95):
    """Same for a frame of abstract-level includes (one row per include)."""
    return macro_threshold([g[col].values for _, g in inc.groupby(by)], target)
