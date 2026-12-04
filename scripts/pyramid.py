"""Screening pyramid (cascade, paper/NOTES.md E2) on the CLEF TAR 2019 candidate sets: MedCPT bi-encoder (review title
as query) -> 0.8B -> 4B -> 9B. Each filter stage keeps part of the records that reached it; the last stage ranks.

- Keep rules: MedCPT keeps the top fraction q of each review's records (its scores are not comparable across reviews);
  a decision model keeps records with P(include) >= t. q and t are fitted for a target sensitivity tau per stage: the
  smallest q / largest t that keep >= tau of the abstract-level includes reaching that stage, pooled over the fitting
  reviews; stages are fitted in order, each on the survivors of the stages before.
- Fitting: val = leave-one-review-out over the 17 val reviews (each review screened with thresholds fitted on the other
  16); test / test_other = thresholds fitted on all 17 val reviews, applied once (no choice on test).
- Final ranking of a review (for MAP, WSS@95%, TNR@95%, R@10%): survivors by the last stage's score, then the records
  dropped at the last filter, by that filter's score, ..., then those dropped at the first stage. End-to-end
  sensitivity = share of a review's includes that reach the last stage (macro over reviews), at both label levels.
- Cost: GPU seconds = sum over model stages of records scored / records per second, with records per second = the
  model's mean over reviews of its per-review vLLM speed on the same split (runs/final/<run>/vllm/speed_reviews.jsonl;
  decision 2026-11-28). MedCPT cost is not counted (a bi-encoder over the candidate set, small next to the LLMs).
  Reported relative to the 9B on every record.
- 0.8B: the whole analysis runs per seed (1-3) with the same 4B and 9B; per-review metrics are averaged over seeds.
- Designs: every subset of {MedCPT, 0.8B, 4B} as filters (in this order) before the 9B as ranker, and the shorter
  pyramids ending in the 4B or the 0.8B; tau in TAUS per filter. "Chosen on val": the cheapest design with val
  end-to-end abstract-level sensitivity >= 95% (LORO), and the cheapest that also keeps the val TNR@95% abs within 1
  point of the 9B on every record; both reported on test as is.

  .venv/bin/python scripts/pyramid.py [--source vllm|pytorch]   -> results/pyramid/
  (pytorch: training-time val scores, val only; for checking the code before the vLLM scores exist)
"""
import argparse, itertools, json, sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "release"))
from screener.metrics import ranked_metrics  # noqa: E402

RUNS = ROOT / "runs/final"
OUT = ROOT / "results/pyramid"
# Continued-adapter recipe since 2026-11-30 (user, FINDINGS 45/46); before: <size>_cochrane_lr0.0001_dta_seed<s>
MODELS = {"0.8B": "0.8B_cochrane_lr0.0001_dta_cont_seed{s}", "4B": "4B_cochrane_lr0.0001_dta_cont_seed1",
          "9B": "9B_cochrane_lr0.0001_dta_cont_seed1"}
SEEDS = (1, 2, 3)
TAUS = (0.9, 0.95, 0.98, 0.99, 1.0)
# Fixed cutoffs on the predicted probability (user, 2026-11-28): no labels needed. Given on the prior-corrected scale
# (entry 36: training include share 0.5 -> natural share of the 71 DTA training topics, 1.75%), where P reads as an
# include probability; the correction is monotone, so each equals one raw cutoff (RAW_CUT), the same for every review.
FIXED = (0.0003, 0.001, 0.003, 0.01, 0.03, 0.1)
PI_TRUE, PI_TRAIN = 0.0175, 0.5


def raw_cut(c: float) -> float:
    z = np.log(c / (1 - c)) - np.log(PI_TRUE / (1 - PI_TRUE)) + np.log(PI_TRAIN / (1 - PI_TRAIN))
    return float(1 / (1 + np.exp(-z)))


def label(t) -> str:
    return f"P>={t[1]:g}" if isinstance(t, tuple) else f"{t:g}"
METRICS = ("MAP", "WSS@95%", "TNR@95%", "R@10%")

ap = argparse.ArgumentParser()
ap.add_argument("--source", default="vllm", choices=["vllm", "pytorch"])
args = ap.parse_args()
SPLITS = ("val", "test", "test_other") if args.source == "vllm" else ("val",)
if args.source == "pytorch" and not (RUNS / MODELS["9B"] / "adapter").exists():
    MODELS["9B"] = MODELS["4B"]   # code check before the 9B exists: the 4B stands in


def model_scores(run: str, split: str) -> pd.DataFrame:
    if args.source == "vllm":
        f = RUNS / run / "vllm" / f"{split}_scores.jsonl"
    else:
        f = sorted((RUNS / run / "val_scores").glob("step-*.jsonl"))[-1]
    df = pd.read_json(f, lines=True)
    return df.assign(pmid=df.record_id.str.removeprefix("pmid:"))[["review_id", "pmid", "p", "label_abstract", "label_final"]]


def speed(size: str, split: str) -> float:
    if args.source != "vllm":
        return {"0.8B": 250.0, "4B": 60.0, "9B": 30.0}[size]   # placeholders, code check only
    r = pd.read_json(RUNS / MODELS[size].format(s=1) / "vllm" / "speed_reviews.jsonl", lines=True)
    return float(r[r.split == split].records_per_s.mean())


def medcpt(split: str) -> pd.DataFrame:
    f = {"val": "val_scores.csv", "test": "test_scores.csv", "test_other": "test_other_scores.csv"}[split]
    m = pd.read_csv(ROOT / "results/medcpt" / f, dtype={"pmid": str})
    m = m.rename(columns={"review": "review_id"})[["review_id", "pmid", "bi"]]
    # rank fraction within the review (1/n = best); ties by PMID
    m = m.sort_values(["review_id", "bi", "pmid"], ascending=[True, False, True])
    m["medcpt"] = -(m.groupby("review_id").cumcount() + 1) / m.groupby("review_id").pmid.transform("size")
    return m[["review_id", "pmid", "medcpt"]]   # higher = better, keep if medcpt >= -q


def table(split: str, seed: int) -> pd.DataFrame:
    df = model_scores(MODELS["9B"], split).rename(columns={"p": "9B"})
    for size in ("0.8B", "4B"):
        s = model_scores(MODELS[size].format(s=seed), split)
        df = df.merge(s[["review_id", "pmid", "p"]].rename(columns={"p": size}), on=["review_id", "pmid"], validate="1:1")
    df = df.merge(medcpt(split), on=["review_id", "pmid"], validate="1:1")
    assert len(df) == len(model_scores(MODELS["9B"], split)), "records differ between systems"
    return df


def fit(df: pd.DataFrame, filters, taus) -> list:
    """Thresholds per filter stage, fitted in order on the pooled records of df (abstract-level includes)."""
    keep, out = np.ones(len(df), bool), []
    for stage, tau in zip(filters, taus):
        s = df[stage].values
        if isinstance(tau, tuple):   # fixed cutoff on the corrected probability: no fitting
            out.append(raw_cut(tau[1]))
            keep &= s >= out[-1]
            continue
        inc = np.sort(s[keep & (df.label_abstract.values == 1)])
        t = inc[int(np.floor((1 - tau) * len(inc)))] if len(inc) else -np.inf  # keeps >= tau of the includes
        out.append(t)
        keep &= s >= t
    return out


def apply(g: pd.DataFrame, filters, thresholds, ranker) -> tuple:
    """Final ranked labels of one review, records scored per model stage, survivors."""
    stage_of = np.full(len(g), len(filters))   # index of the stage where a record is dropped (len = survived)
    alive = np.ones(len(g), bool)
    scored = {}
    for k, (stage, t) in enumerate(zip(filters, thresholds)):
        if stage != "medcpt":
            scored[stage] = int(alive.sum())
        drop = alive & (g[stage].values < t)
        stage_of[drop] = k
        alive &= ~drop
    scored[ranker] = int(alive.sum())
    order_key = np.where(stage_of == len(filters), g[ranker].values, 0.0)
    for k, stage in enumerate(filters):
        order_key = np.where(stage_of == k, g[stage].values, order_key)
    ranked = g.assign(_stage=stage_of, _key=order_key).sort_values(["_stage", "_key", "pmid"], ascending=[False, False, True])
    return ranked, scored, alive


def evaluate(df: pd.DataFrame, filters, taus, ranker, loro: bool, fit_df=None) -> pd.DataFrame:
    rows = []
    for rid, g in df.groupby("review_id"):
        thr = fit(df[df.review_id != rid] if loro else fit_df, filters, taus)
        ranked, scored, alive = apply(g, filters, thr, ranker)
        r = {"review_id": rid, "records": len(g), **{f"scored {k}": v for k, v in scored.items()}}
        for lvl, col in (("abstract", "label_abstract"), ("content", "label_final")):
            y = g[col].values
            if y.sum():
                r[f"sensitivity {lvl}"] = y[alive].sum() / y.sum()
                m = ranked_metrics(ranked[col].values)
                r.update({f"{k} {lvl}": v * 100 for k, v in m.items() if k in METRICS})
        rows.append(r)
    return pd.DataFrame(rows)


def designs():
    for ranker, pool in (("9B", ["medcpt", "0.8B", "4B"]), ("4B", ["medcpt", "0.8B"]), ("0.8B", ["medcpt"])):
        for n in range(len(pool) + 1):
            for filters in itertools.combinations(pool, n):
                options = [TAUS if f == "medcpt" else TAUS + tuple(("P", c) for c in FIXED) for f in filters]
                for taus in itertools.product(*options):
                    yield list(filters), list(taus), ranker


OUT.mkdir(parents=True, exist_ok=True)
val_tables = {s: table("val", s) for s in SEEDS}
summary = []
for split in SPLITS:
    tabs = val_tables if split == "val" else {s: table(split, s) for s in SEEDS}
    rate = {k: speed(k, split) for k in MODELS}
    per_review = []
    for filters, taus, ranker in designs():
        name = " -> ".join([f"{f}@{label(t)}" for f, t in zip(filters, taus)] + [ranker])
        res = [evaluate(tabs[s], filters, taus, ranker, loro=split == "val", fit_df=val_tables[s]).assign(seed=s)
               for s in SEEDS]
        r = pd.concat(res)
        mean_rev = r.drop(columns="seed").groupby("review_id").mean()   # per review: mean over seeds
        per_review.append(mean_rev.assign(design=name))
        cost = sum(mean_rev.get(f"scored {k}", pd.Series(0.0)).sum() / rate[k] for k in MODELS)
        full9 = mean_rev.records.sum() / rate["9B"]
        row = {"split": split, "design": name, "ranker": ranker, "filters": "+".join(filters) or "-",
               "taus": ",".join(label(t) for t in taus),
               "label-free": all(isinstance(t, tuple) for t in taus) and "medcpt" not in filters, "GPU s": round(cost, 1), "cost vs 9B on all": round(cost / full9, 3)}
        for k in MODELS:
            if f"scored {k}" in mean_rev:
                row[f"share scored {k}"] = round(mean_rev[f"scored {k}"].sum() / mean_rev.records.sum(), 3)
        for c in mean_rev.columns:
            if c.startswith(("sensitivity", *METRICS)):
                row[c] = round(mean_rev[c].mean() * (100 if c.startswith("sensitivity") else 1), 1)
        summary.append(row)
    pd.concat(per_review).to_csv(OUT / f"per_review_{split}.csv")
    json.dump(rate, open(OUT / f"speed_{split}.json", "w"), indent=1)

summ = pd.DataFrame(summary)
summ.to_csv(OUT / "summary.csv", index=False)
val = summ[summ.split == "val"]
ok = val[val["sensitivity abstract"] >= 95].sort_values("GPU s")
chosen = ok.iloc[0].design if len(ok) else None
# second choice: the cheapest design that keeps the ranking quality of the 9B on every record (val TNR@95% abs within 1)
ref = val[val.design == "9B"]["TNR@95% abstract"].iloc[0]
ok2 = val[(val["sensitivity abstract"] >= 95) & (val["TNR@95% abstract"] >= ref - 1)].sort_values("GPU s")
chosen2 = ok2.iloc[0].design if len(ok2) else None
# the same two choices among label-free designs (only fixed probability cutoffs, no MedCPT share fitted on labels)
lf = val[val["label-free"] & (val.filters != "-")]
ok3 = lf[lf["sensitivity abstract"] >= 95].sort_values("GPU s")
chosen3 = ok3.iloc[0].design if len(ok3) else None
ok4 = lf[(lf["sensitivity abstract"] >= 95) & (lf["TNR@95% abstract"] >= ref - 1)].sort_values("GPU s")
chosen4 = ok4.iloc[0].design if len(ok4) else None
cols = ["design", "cost vs 9B on all", "sensitivity abstract", "sensitivity content", "MAP abstract", "WSS@95% abstract",
        "TNR@95% abstract", "MAP content", "TNR@95% content"]
with open(OUT / "report.md", "w") as f:
    f.write(f"# Pyramid (source: {args.source})\n\nChosen on val (cheapest with val end-to-end abstract-level sensitivity "
            f">= 95%, LORO): **{chosen}**\n\nChosen on val, quality kept (cheapest with sensitivity >= 95% and TNR@95% abs "
            f"within 1 point of the 9B on all records): **{chosen2}**\n\n"
            f"Label-free (fixed cutoffs on the prior-corrected P, no fitted threshold), same two rules: **{chosen3}** / "
            f"**{chosen4}**\n\nRaw cutoff per corrected cutoff: "
            + ", ".join(f"{c:g} -> {raw_cut(c):.4f}" for c in FIXED) + "\n\n")
    for split in SPLITS:
        s = summ[summ.split == split]
        f.write(f"## {split}\n\nSingle models and the chosen design:\n\n")
        f.write(s[s.design.isin(["9B", "4B", "0.8B", chosen, chosen2, chosen3, chosen4])][cols].to_markdown(index=False) + "\n\n")
        # cost/sensitivity frontier on this split (for the plot; not a choice)
        fr = s.sort_values("GPU s")
        fr = fr[fr["sensitivity abstract"].cummax() == fr["sensitivity abstract"]].drop_duplicates("sensitivity abstract")
        f.write("Frontier (lowest cost for each sensitivity level reached):\n\n" + fr[cols].to_markdown(index=False) + "\n\n")
        lfs = s[s["label-free"] & (s.filters != "-")].sort_values("GPU s")
        lfs = lfs[lfs["sensitivity abstract"].cummax() == lfs["sensitivity abstract"]].drop_duplicates("sensitivity abstract")
        f.write("Label-free frontier (fixed cutoffs only):\n\n" + lfs[cols].to_markdown(index=False) + "\n\n")
print(open(OUT / "report.md").read())
