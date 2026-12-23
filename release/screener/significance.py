"""Every significance test of the paper, from the per-review values in results/per_review.tsv.

A test compares two systems on the same reviews: exact two-sided paired randomization test over the per-review
differences (metrics.randomization_p), with the 95% bootstrap confidence interval of the mean difference
(metrics.bootstrap_ci). The Holm correction covers all tests of one family; `families()` lists them."""
import pandas as pd

from . import HOME, data
from .metrics import bootstrap_ci, holm, randomization_p

PER_REVIEW = HOME / "results" / "per_review.tsv"
OURS = ["PicoJev-0.8B", "PicoJev-4B", "PicoJev-9B"]
SIZES = ["0.8B", "4B", "9B"]
RANKING = ["MAP", "WSS@95%", "TNR@95%"]
BOTH = ["abstract", "content"]


def cross(a, b, levels, metrics):
    return [(x, y, level, m) for x in a for y in b for level in levels for m in metrics]


def paired_up(a, b, levels, metrics):
    return [(x, y, level, m) for x, y in zip(a, b, strict=True) for level in levels for m in metrics]


def families() -> dict:
    """{family: (table in per_review.tsv, reviews or None for all, [(system A, system B, level, metric)])}"""
    main = cross(OURS, ["Jev", "LGAR", "monoT5-3B", "MedCPT", "BM25"], BOTH, RANKING)
    out = {"main results, all reviews": ("main", None, main)}   # abstract-level and content-level table together
    for group, reviews in data.TEST.items():
        out[f"main results, {group}"] = ("main", reviews, main)
    out["fine-tuned vs base model"] = ("main", None, paired_up(OURS, [f"OneJev-{s}" for s in SIZES], BOTH, RANKING))
    out["ROC-AUC"] = ("roc", None, cross(OURS, ["Jev", "LGAR", "BM25"], BOTH, ["AUC"]))
    out["per-criterion questions"] = ("questions", None, [
        *paired_up([f"PicoJev-{s}, questions" for s in SIZES], [f"OneJev-{s}, questions" for s in SIZES], BOTH, RANKING),
        *cross([f"PicoJev-{s}, questions" for s in SIZES] + [f"PicoJev-{s}, all criteria" for s in SIZES],
               ["Akinseloyin et al. (published)"], ["abstract"], ["MAP", "WSS@95%"])])
    out["criteria swap"] = ("swap", None, [
        t for s in SIZES for t in cross([f"PicoJev-{s}, other criteria", f"PicoJev-{s}, no criteria"],
                                        [f"PicoJev-{s}, own criteria"], ["abstract"], ["MAP", "WSS@95%"])])
    out["training stages"] = ("stages", None, cross(["Cochrane only", "CLEF, 1 epoch", "CLEF, 13 epochs"],
                                                    ["Cochrane -> CLEF"], BOTH, RANKING))
    out["reranker"] = ("reranker", None, paired_up(OURS, [f"Reranker-{s}, fine-tuned" for s in ("0.6B", "4B", "8B")],
                                                   BOTH, RANKING))
    out["SYNERGY+"] = ("synergy", None, cross(OURS, ["ASReview TF-IDF", "ASReview mxbai", "ASReview e5"], ["content"],
                                              ["MAP", "WSS@95%"]))
    out["search over PubMed"] = ("subtask1", None, [
        *cross(["BM25"], ["MedCPT"], ["abstract"], ["R@100", "R@1000", "R@5000", "R@50000", "MAP"]),
        *cross(["PicoJev-0.8B", "PicoJev-9B"], ["MedCPT"], ["abstract"], ["R@100", "R@1000", "R@5000", "MAP"])])
    # recall after reading 25, 50 or 100% as many records as the Boolean search returned
    out["equal reading budget"] = ("budget", None, [
        (f"PicoJev-{s}, {a}", f"PicoJev-{s}, {b}", "abstract", m) for s in ("0.8B", "9B")
        for a, b in (("dense", "Boolean"), ("union", "Boolean"), ("union", "dense")) for m in ("R@25%", "R@50%", "R@100%")])
    return out


def run(names=None, values=None) -> pd.DataFrame:
    """One row per test; `names`: only these families; `values`: per-review values (default: the paper's)."""
    if values is None:
        values = pd.read_csv(PER_REVIEW, sep="\t")
    values = values.set_index(["table", "system", "level", "metric", "review_id"]).value
    values = {k: v.droplevel([0, 1, 2, 3]) for k, v in values.groupby(level=[0, 1, 2, 3], sort=False)}
    out = []
    for name, (table, reviews, tests) in families().items():
        if names is not None and name not in names:
            continue
        rows = []
        for a, b, level, metric in tests:
            va, vb = values[table, a, level, metric], values[table, b, level, metric]
            assert set(va.index) == set(vb.index), (name, a, b, level, metric)
            d = va - vb.reindex(va.index)   # file order of A: the bootstrap draws by position, so the CI stays the same
            if reviews is not None:
                d = d[d.index.isin(reviews)]
            low, high = bootstrap_ci(d.values)
            rows.append({"family": name, "A": a, "B": b, "level": level, "metric": metric, "reviews": len(d),
                         "A-B": d.mean(), "CI low": low, "CI high": high,
                         "A>B": f"{(d > 0).sum()}/{len(d)}", "p": randomization_p(d.values)})
        rows = pd.DataFrame(rows)
        rows["p Holm"] = holm(rows.p)
        out.append(rows)
    out = pd.concat(out, ignore_index=True)
    out["significant"] = out["p Holm"] < 0.05
    return out
