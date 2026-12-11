"""Why zero-shot systems look better at the content level: where each system ranks the two kinds of abstract-level
includes on the 31 CLEF TAR 2019 test reviews (user TODO in sections/discussion.tex, 2026-12-11).

Nothing is re-scored and nothing is chosen from this: cached test scores of the frozen systems.
  content includes        label_final == 1 (included after full text)
  abstract-only includes  label_abstract == 1 and label_final == 0 (kept at screening, excluded on the full text)
  excludes                label_abstract == 0
Per review and system, AUROC of each kind of include against the excludes, and of content against abstract-only
includes; macro over the reviews that have both kinds of includes. 0.8B fine-tuned: mean of the 3 seeds per review.
Paired difference to Jev: mean and 95% bootstrap CI over reviews (10,000 resamples, seed 0).
  .venv/bin/python scripts/label_level_split.py
  -> results/label_level_split/{per_review.csv,summary.csv,diff_vs_jev.csv}
"""
from pathlib import Path
import numpy as np, pandas as pd

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "results/label_level_split"; OUT.mkdir(parents=True, exist_ok=True)
SPLITS = ["test", "test_other"]
LGAR = ROOT / "results/lgar/llama-3.3-70b__coreweave-fp16__scale0-19__rq"
OURS = {"PicoJev-0.8B": [f"0.8B_cochrane_lr0.0001_dta_cont_seed{i}" for i in (1, 2, 3)],
        "PicoJev-4B": ["4B_cochrane_lr0.0001_dta_cont_seed1"], "PicoJev-9B": ["9B_cochrane_lr0.0001_dta_cont_seed1"],
        "base 0.8B": ["base_0.8B_seed0"], "base 4B": ["base_4B_seed0"], "base 9B": ["base_9B_seed0"]}


def ours(run):
    return pd.concat(pd.read_json(ROOT / f"runs/final/{run}/vllm/{s}_scores.jsonl", lines=True) for s in SPLITS)


def auroc(pos, neg):
    r = pd.Series(np.concatenate([pos, neg])).rank().to_numpy()   # average ranks for ties
    return 100 * (r[:len(pos)].sum() - len(pos) * (len(pos) + 1) / 2) / (len(pos) * len(neg))


labels = ours(OURS["PicoJev-9B"][0])[["review_id", "record_id", "label_abstract", "label_final"]]
assert len(labels) == 82_421 and labels.review_id.nunique() == 31
runs = {name: [ours(r)[["review_id", "record_id", "p"]] for r in rs] for name, rs in OURS.items()}
runs["Jev"] = [pd.concat(pd.read_csv(ROOT / f"results/jev_release/{s}/scores.csv") for s in SPLITS)[["review_id", "record_id", "p"]]]
lg = pd.concat(pd.read_csv(LGAR / f"final_ranking{sfx}.csv") for sfx in ("", "_test_other"))
runs["LGAR"] = [pd.DataFrame(dict(review_id=lg.review, record_id="pmid:" + lg.pmid.astype(str), p=lg.lgar))]  # final rank, negated

rows = []
for name, frames in runs.items():
    for seed, f in enumerate(frames):
        d = labels.merge(f, on=["review_id", "record_id"], how="left", validate="one_to_one")
        assert d.p.notna().all(), name
        for rid, g in d.groupby("review_id"):
            con, abo, exc = (g.p[m].to_numpy() for m in (g.label_final == 1, (g.label_abstract == 1) & (g.label_final == 0),
                                                         g.label_abstract == 0))
            if len(con) and len(abo):
                rows.append(dict(system=name, seed=seed, review_id=rid, n_content=len(con), n_abs_only=len(abo),
                                 auc_content_vs_exc=auroc(con, exc), auc_absonly_vs_exc=auroc(abo, exc),
                                 auc_content_vs_absonly=auroc(con, abo)))
per = pd.DataFrame(rows).groupby(["system", "review_id"], as_index=False).mean(numeric_only=True).drop(columns="seed")
per.to_csv(OUT / "per_review.csv", index=False)
COLS = ["auc_content_vs_exc", "auc_absonly_vs_exc", "auc_content_vs_absonly"]
order = ["PicoJev-0.8B", "PicoJev-4B", "PicoJev-9B", "base 0.8B", "base 4B", "base 9B", "Jev", "LGAR"]
summ = per.groupby("system")[COLS].mean().loc[order]
summ.insert(0, "reviews", per.groupby("system").review_id.nunique())
summ.to_csv(OUT / "summary.csv")
print(f"includes over these reviews: content {int(per[per.system == 'Jev'].n_content.sum())}, "
      f"abstract-only {int(per[per.system == 'Jev'].n_abs_only.sum())}")
print(summ.round(1).to_string())

rng = np.random.default_rng(0)
wide = per.pivot(index="review_id", columns="system", values=COLS)
diffs = []
for c in COLS:
    for s in order:
        if s == "Jev":
            continue
        x = (wide[c][s] - wide[c]["Jev"]).to_numpy()
        b = x[rng.integers(0, len(x), (10_000, len(x)))].mean(1)
        diffs.append(dict(metric=c, system=s, diff_vs_jev=x.mean(), lo=np.percentile(b, 2.5), hi=np.percentile(b, 97.5),
                          better=int((x > 0).sum()), n=len(x)))
diffs = pd.DataFrame(diffs); diffs.to_csv(OUT / "diff_vs_jev.csv", index=False)
print(diffs.round(1).to_string(index=False))
