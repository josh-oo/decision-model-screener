"""PubMedQA transfer report from the cached scores (scripts/score_vllm_pubmedqa.py; runs/pubmedqa.sh).

  .venv/bin/python scripts/pubmedqa_report.py

500 PQA-L test items, labels yes/no/maybe (PubMedQA expert labels). Prediction = argmax over the 3 options.
Metrics: accuracy and macro-F1 (the PubMedQA metrics), top-label ECE (10 equal-width bins, as arXiv 2609.34024), Brier (3 classes), and
AUROC of p(yes) / (p(yes) + p(no)) on the 445 yes/no items (ranking quality without the maybe class), and AUROC of the
selected-option probability for correct vs incorrect answers (as arXiv 2609.34024).
Fine-tuned 0.8B = mean over seeds 1-3 of each metric; 4B, 9B: seed 1 (as in the paper tables). Paired bootstrap over
items (2,000 resamples) for fine-tuned - untrained per size; for the 0.8B the per-item values are averaged over seeds.
Also: all metrics without the 12 items whose abstract is a training record (screening record only, no QA label).
Writes results/pubmedqa/{summary.csv,paired.csv,report.md}.
"""
from pathlib import Path

import numpy as np
import pandas as pd


ROOT = Path(__file__).resolve().parent.parent
RUNS, OUT = ROOT / "runs/final", ROOT / "results/pubmedqa"
OPTS = ["yes", "no", "maybe"]
SYSTEMS = {f"untrained {s}": [f"base_{s}_seed0"] for s in ("0.8B", "4B", "9B")}
SYSTEMS |= {"fine-tuned 0.8B": [f"0.8B_cochrane_lr0.0001_dta_cont_seed{i}" for i in (1, 2, 3)],
            "fine-tuned 4B": ["4B_cochrane_lr0.0001_dta_cont_seed1"], "fine-tuned 9B": ["9B_cochrane_lr0.0001_dta_cont_seed1"]}
rng = np.random.default_rng(0)


def roc_auc_score(pos, score):
    """AUROC via the rank-sum (ties get average ranks)."""
    pos = np.asarray(pos, bool)
    r = pd.Series(score).rank().to_numpy()
    n1, n0 = pos.sum(), (~pos).sum()
    return (r[pos].sum() - n1 * (n1 + 1) / 2) / (n1 * n0)


def f1_score(y, pred, average="macro", labels=(0, 1, 2)):
    f = []
    for c in labels:
        tp, fp, fn = ((pred == c) & (y == c)).sum(), ((pred == c) & (y != c)).sum(), ((pred != c) & (y == c)).sum()
        f.append(2 * tp / (2 * tp + fp + fn) if tp + fp + fn else 0.0)
    return float(np.mean(f))


def load(run):
    d = pd.read_json(RUNS / run / "vllm_pubmedqa" / "test_scores.jsonl", lines=True)
    assert len(d) == 500, run
    return d


def ece(conf, correct, bins=10):
    idx = np.minimum((conf * bins).astype(int), bins - 1)
    return sum(abs(correct[idx == b].mean() - conf[idx == b].mean()) * (idx == b).mean() for b in range(bins) if (idx == b).any())


def metrics(d):
    P = d[[f"p_{o}" for o in OPTS]].to_numpy()
    y = d.label.map(OPTS.index).to_numpy()
    pred = P.argmax(1)
    yn = y < 2
    pyes = P[yn, 0] / (P[yn, 0] + P[yn, 1])
    return {"accuracy": 100 * (pred == y).mean(), "macro-F1": 100 * f1_score(y, pred, average="macro", labels=[0, 1, 2]),
            "ECE": 100 * ece(P.max(1), (pred == y).astype(float)), "Brier": (np.square(P - np.eye(3)[y]).sum(1)).mean(),
            "AUROC yes/no": 100 * roc_auc_score(y[yn] == 0, pyes),
            "AUROC correct": 100 * roc_auc_score(pred == y, P.max(1)),  # correct vs incorrect answers, as arXiv 2609.34024
            **{f"pred {o} %": 100 * (pred == i).mean() for i, o in enumerate(OPTS)}}


rows, item = [], {}
for name, runs in SYSTEMS.items():
    ds = [load(r) for r in runs]
    for subset, keep in (("all 500", None), ("without 12 training abstracts", "clean")):
        ms = [metrics(d if keep is None else d[~d.in_training_rows]) for d in ds]
        rows.append({"system": name, "items": subset, "n": len(ds[0]) if keep is None else int((~ds[0].in_training_rows).sum()),
                     **pd.DataFrame(ms).mean().round(2).to_dict()})
    P = np.mean([d[[f"p_{o}" for o in OPTS]].to_numpy() for d in ds], 0)  # only for the bootstrap of the per-item values
    y = ds[0].label.map(OPTS.index).to_numpy()
    item[name] = {"correct": np.mean([(d[[f"p_{o}" for o in OPTS]].to_numpy().argmax(1) == y) for d in ds], 0), "y": y,
                  "pyes": [d.p_yes.to_numpy() / (d.p_yes + d.p_no).to_numpy() for d in ds]}

summary = pd.DataFrame(rows)
paired = []
for size in ("0.8B", "4B", "9B"):
    a, b = item[f"fine-tuned {size}"], item[f"untrained {size}"]
    yn = a["y"] < 2
    diffs, aucs = [], []
    for _ in range(2000):
        i = rng.integers(0, 500, 500)
        diffs.append(100 * (a["correct"][i].mean() - b["correct"][i].mean()))
        j = i[yn[i]]
        aucs.append(100 * (np.mean([roc_auc_score(a["y"][j] == 0, p[j]) for p in a["pyes"]])
                           - np.mean([roc_auc_score(b["y"][j] == 0, p[j]) for p in b["pyes"]])))
    for m, v, bs in (("accuracy", 100 * (a["correct"].mean() - b["correct"].mean()), diffs),
                     ("AUROC yes/no", np.mean([roc_auc_score(a["y"][yn] == 0, p[yn]) for p in a["pyes"]]) * 100
                      - np.mean([roc_auc_score(b["y"][yn] == 0, p[yn]) for p in b["pyes"]]) * 100, aucs)):
        paired.append({"size": size, "metric": m, "fine-tuned - untrained": round(v, 2),
                       "CI low": round(np.percentile(bs, 2.5), 2), "CI high": round(np.percentile(bs, 97.5), 2)})
paired = pd.DataFrame(paired)

OUT.mkdir(parents=True, exist_ok=True)
summary.to_csv(OUT / "summary.csv", index=False)
paired.to_csv(OUT / "paired.csv", index=False)
with open(OUT / "report.md", "w") as f:
    f.write("# PubMedQA (PQA-L test, 500 items) — transfer check\n\nWritten by scripts/pubmedqa_report.py. "
            "Reasoning-required setting, 3-option Choice, argmax prediction; labels: PubMedQA expert labels "
            "(276 yes / 169 no / 55 maybe). Fine-tuned 0.8B = mean of 3 seeds; 4B, 9B = seed 1. Scored once per model.\n\n")
    f.write(summary.to_markdown(index=False) + "\n\n## Paired (95% bootstrap CI over items)\n\n")
    f.write(paired.to_markdown(index=False) + "\n")
print((OUT / "report.md").read_text())
