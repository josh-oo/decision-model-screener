"""Per-review values of your own runs, in the format of results/per_review.tsv.

3_evaluate.ipynb writes RUNS/results/evaluate.tsv, 4_search.ipynb writes RUNS/results/search.tsv. 5_significance.ipynb puts
them in place of the paper's values; everything this repository does not run keeps the value of results/per_review.tsv."""
import pandas as pd

from . import HOME, RUNS
from .metrics import per_review

PAPER = HOME / "results" / "per_review.tsv"
OWN = RUNS / "results"
KEY = ["table", "system", "level", "metric", "review_id"]
RANKING = ["MAP", "WSS@95%", "TNR@95%"]
STAGES = {"PicoJev-0.8B": "Cochrane -> CLEF", "Cochrane-only-0.8B": "Cochrane only", "CLEF-only-0.8B": "CLEF, 1 epoch",
          "CLEF-only-2600steps-0.8B": "CLEF, 13 epochs"}


def auc(p, y) -> float:
    """ROC-AUC, ties counted half."""
    pos = int(y.sum())
    return (p.rank()[y == 1].sum() - pos * (pos + 1) / 2) / (pos * (len(y) - pos))


def system_values(runs: list, split: str) -> pd.DataFrame:
    """level, metric, review_id, value (percent): the mean over the runs (seeds) of a system."""
    out = []
    for run in runs:
        s = pd.read_json(RUNS / run / f"{split}_scores.jsonl", lines=True)
        out.append(per_review(s))
        out.append(pd.DataFrame([{"level": level, "metric": "AUC", "review_id": r, "value": 100 * auc(g.p, g[f"label_{level}"])}
                                 for level in ("abstract", "final") for r, g in s.groupby("review_id")
                                 if g[f"label_{level}"].any()]))
    out = pd.concat(out).replace({"level": {"final": "content"}})
    return out.groupby(["level", "metric", "review_id"], as_index=False).value.mean()


def save(name: str, parts: list):
    OWN.mkdir(parents=True, exist_ok=True)
    pd.concat(parts)[[*KEY, "value"]].to_csv(OWN / f"{name}.tsv", sep="\t", index=False)


def save_evaluation(values: dict):
    """values: {split: {system: system_values(...)}}."""
    parts = []
    for system, v in values["test"].items():
        ranking = v[v.metric.isin(RANKING)]
        parts.append(ranking.assign(table="main", system=system))
        if system.startswith("PicoJev"):
            parts.append(ranking.assign(table="reranker", system=system))
            parts.append(v[v.metric == "AUC"].assign(table="roc", system=system))
    for system, v in values.get("val", {}).items():
        parts.append(v[v.metric.isin(RANKING)].assign(table="stages", system=STAGES[system]))
    save("evaluate", parts)


def save_search(ranking: pd.DataFrame, budget: pd.DataFrame):
    """The tables of search.evaluate."""
    ranking = ranking.melt(["system", "review_id"], var_name="metric").assign(table="subtask1", level="abstract")
    budget = budget.assign(system=budget.system + ", " + budget.pool).drop(columns="pool")
    budget = budget.melt(["system", "review_id"], var_name="metric").assign(table="budget", level="abstract")
    save("search", [ranking, budget])


def combined() -> pd.DataFrame:
    """The paper's per-review values with yours in their place; column `source`: "your runs" or "paper"."""
    out = pd.read_csv(PAPER, sep="\t").assign(source="paper").set_index(KEY)
    for path in sorted(OWN.glob("*.tsv")):
        own = pd.read_csv(path, sep="\t").set_index(KEY)
        unknown = own.index.difference(out.index)
        assert own.index.is_unique and unknown.empty, f"{path}: values the paper does not have, e.g. {unknown[:3].tolist()}"
        out.loc[own.index, "value"] = own.value
        out.loc[own.index, "source"] = "your runs"
    return out.reset_index()
