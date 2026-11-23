"""Numbers for the summary slides, computed from cached scores only (no API calls, no GPU).

Writes CSVs to slides/:
  model_comparison_val.csv   ranking metrics per model, 17 CLEF TAR 2019 val reviews (abstract / content labels)
  delta_vs_jev_val.csv       per-review difference to zero-shot Jev, bootstrap CI, reviews better / worse
  threshold_sweep_val.csv    sensitivity / specificity / share flagged at fixed score thresholds
  operating_point_val.csv    threshold giving >= 95% pooled sensitivity (abstract level), and what it yields
  offtopic_fpr_4b.csv        4B: share of records flagged when scored against an unrelated review's criteria
  jev_vs_lgar_test.csv       Jev zero-shot vs LGAR on the 20 test reviews (from FINDINGS entries 1-3, LGAR paper)
  pubmed_time_cost.csv       one pass over PubMed per model: hours and cost
  pubmed_flagged.csv         records flagged per review on a full PubMed pass at the 95%-sensitivity threshold
"""
import glob
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
import screening as S  # noqa: E402

OUT = ROOT / "slides"
OUT.mkdir(exist_ok=True)
RUNS = ROOT / "runs"
P = "Qwen3.5-0.8B__review-criteria__record-title+abstract__label-abstract_else_final__train-neg1__steps844__sched4220__warmup60"
STEPS = (100, 200, 300, 422, 633, 844)
LEVELS = {"abstract": "abs", "final": "content"}

base = pd.read_json(ROOT / "results/requests__review-criteria__record-title+abstract__label-abstract_else_final__val/scores.jsonl",
                    lines=True)
for lvl in LEVELS:
    base[f"label_{lvl}"] = base[f"label_{lvl}"].fillna(0).astype(int)


def load(path):
    s = pd.read_json(path, lines=True)[["review_id", "record_id", "p"]]
    df = base.merge(s, on=["review_id", "record_id"])
    assert len(df) == len(base), path
    return df


def jev_df():
    return base.assign(p=base.jev)


def bm25_df():
    return base.assign(p=base.bm25)


# name -> (list of score sets used for ranking metrics, list of score sets used for threshold metrics, tiebreak)
laya = load(RUNS / "laya-multilingual__review-criteria__record-title+abstract__label-abstract_else_final__train-neg1/val_scores/step-001266.jsonl")
q4b = load(RUNS / "Qwen3.5-4B__review-criteria__record-title+abstract__label-abstract_else_final__train-neg1/val_scores/step-000844.jsonl")
# Single models only: seed 1, last checkpoint (step 844), fixed in advance (no checkpoint chosen on val).
lab1 = load(RUNS / f"{P}__seed1/val_scores/step-000844.jsonl")
kd1 = load(RUNS / f"{P}__kd-4b-w0.5__seed1/val_scores/step-000844.jsonl")
MODELS = {
    "BM25 (review title as query)": ([bm25_df()], None, ("record_id",)),
    "Laya multilingual fine-tuned (entry 9)": ([laya], [laya], ("record_id",)),
    "Qwen3.5-0.8B fine-tuned, labels only (entry 13, seed 1, step 844)": ([lab1], [lab1], ("record_id",)),
    "Qwen3.5-0.8B distilled from 4B (entry 15, seed 1, step 844)": ([kd1], [kd1], ("record_id",)),
    "Qwen3.5-4B fine-tuned (entry 10, step 844)": ([q4b], [q4b], ("record_id",)),
    "Jev zero-shot (typesafe/jev-1.14)": ([jev_df()], [jev_df()], ("bm25", "record_id")),
}


def per_review(df, level, tiebreak):
    out = {}
    for rid, g in df.groupby("review_id"):
        y = g[f"label_{level}"]
        if y.sum():
            asc = [False] + [t == "record_id" for t in tiebreak]
            out[rid] = S.metrics(g.sort_values(["p", *tiebreak], ascending=asc)[f"label_{level}"])
    return out


def mean_metrics(dfs, level, tiebreak):
    per = [pd.DataFrame(per_review(d, level, tiebreak)).T for d in dfs]
    return pd.concat(per).groupby(level=0).mean()  # per review, averaged over score sets


# ---------------------------------------------------------------- ranking metrics
rng = np.random.default_rng(0)
rows, per = [], {}
for level, tag in LEVELS.items():
    rand = {}
    for rid, g in base.groupby("review_id"):
        y = g[f"label_{level}"].values
        if y.sum():
            rand[rid] = pd.DataFrame([S.metrics(rng.permutation(y)) for _ in range(50)]).mean()
    per[level, "Random order"] = pd.DataFrame(rand).T
    for name, (dfs, _, tb) in MODELS.items():
        per[level, name] = mean_metrics(dfs, level, tb)
for (level, name), m in per.items():
    r = {"model": name, "labels": LEVELS[level], "reviews": len(m)}
    r |= {k: round(100 * m[k].mean(), 1) for k in ("MAP", "R@5%", "R@10%", "R@20%", "WSS@95%", "TNR@95%", "WSS@100%")}
    rows.append(r)
comp = pd.DataFrame(rows)
order = ["Random order", *MODELS]
comp["o"] = comp.model.map(order.index)
comp = comp.sort_values(["labels", "o"]).drop(columns="o")
comp.to_csv(OUT / "model_comparison_val.csv", index=False)

drows = []
for level in LEVELS:
    ref = per[level, "Jev zero-shot (typesafe/jev-1.14)"]
    for name in MODELS:
        if name.startswith("Jev"):
            continue
        for metric in ("MAP", "WSS@95%"):
            d = 100 * (per[level, name][metric] - ref[metric]).dropna().values
            bs = [np.random.default_rng(i).choice(d, len(d)).mean() for i in range(5000)]
            drows.append({"model": name, "labels": LEVELS[level], "metric": metric, "delta_vs_jev": round(d.mean(), 1),
                          "ci_low": round(np.percentile(bs, 2.5), 1), "ci_high": round(np.percentile(bs, 97.5), 1),
                          "reviews_better": int((d > 0).sum()), "reviews_worse": int((d < 0).sum()), "reviews": len(d)})
pd.DataFrame(drows).to_csv(OUT / "delta_vs_jev_val.csv", index=False)


# ---------------------------------------------------------------- thresholds
def at_threshold(df, t):
    out = {"flagged_pct": 100 * (df.p >= t).mean()}
    for level, tag in LEVELS.items():
        y, pred = df[f"label_{level}"] == 1, df.p >= t
        out[f"sens_pooled_{tag}"] = 100 * (pred & y).sum() / y.sum()
        out[f"spec_pooled_{tag}"] = 100 * (~pred & ~y).sum() / (~y).sum()
        sens, spec = [], []
        for _, g in df.groupby("review_id"):
            yy, pp = g[f"label_{level}"] == 1, g.p >= t
            if yy.any():
                sens.append((pp & yy).sum() / yy.sum())
            spec.append((~pp & ~yy).sum() / (~yy).sum())
        out[f"sens_macro_{tag}"] = 100 * np.mean(sens)
        out[f"spec_macro_{tag}"] = 100 * np.mean(spec)
    return out


THRESHOLDS = (0.01, 0.02, 0.05, 0.1, 0.2, 0.3, 0.5, 0.7, 0.9)
sweep = []
for name, (_, dfs, _) in MODELS.items():
    if dfs is None:
        continue
    for t in THRESHOLDS:
        m = pd.DataFrame([at_threshold(d, t) for d in dfs]).mean()
        sweep.append({"model": name, "threshold": t, **m.round(1).to_dict()})
pd.DataFrame(sweep).to_csv(OUT / "threshold_sweep_val.csv", index=False)

off = pd.read_json(RUNS / "Qwen3.5-4B__review-criteria__record-title+abstract__label-abstract_else_final__train-neg1/criteria_test/step-844/other-review.jsonl",
                   lines=True)
pd.DataFrame([{"threshold": t, "offtopic_flagged_pct": round(100 * (off.p >= t).mean(), 3),
               "offtopic_spec_pct": round(100 * (off.p < t).mean(), 3), "records": len(off)}
              for t in (*THRESHOLDS, 0.95, 0.99)]).to_csv(OUT / "offtopic_fpr_4b.csv", index=False)


def t95(df):
    """Largest threshold with pooled abstract-level sensitivity >= 95% (chosen on val itself: optimistic)."""
    p = np.sort(df.loc[df.label_abstract == 1, "p"].values)
    return p[int(np.floor(0.05 * len(p)))]


ops = []
for name, (_, dfs, _) in MODELS.items():
    if dfs is None:
        continue
    res = []
    for d in dfs:
        t = t95(d)
        res.append({"threshold": t, **at_threshold(d, t)})
    m = pd.DataFrame(res).mean()
    row = {"model": name, **m.round(2).to_dict()}
    if name.startswith("Qwen3.5-4B"):
        row["offtopic_spec_pct_4b"] = round(100 * (off.p < res[0]["threshold"]).mean(), 3)
    ops.append(row)
ops = pd.DataFrame(ops)
ops.to_csv(OUT / "operating_point_val.csv", index=False)

# ---------------------------------------------------------------- PubMed: time and cost
PUBMED, ABS, TITLE = 41_467_472, 29_766_160, 11_701_312   # NCBI E-utilities, 2026-11-20 (INFERENCE.md)
GPU_USD_H, GPU_USD_H_LO, GPU_USD_H_HI = 2.10, 1.10, 4.50  # RTX PRO 6000 on-demand: median / low / high (web, Nov 2026)
GPU_KW, EUR_KWH = 0.6, 0.30                               # board power limit (not measured) and assumed electricity price

# Jev: cost and observed rate from the val cache (cost from the API's usage field; rate from response ids, 16 workers)
req = ROOT / "data/processed/training/requests/review-criteria__record-title+abstract__label-abstract_else_final"
has_abs = {}
for row, meta in zip(open(req / "val.jsonl"), open(req / "val.meta.jsonl")):
    r, m = json.loads(row), json.loads(meta)
    has_abs[m["review_id"], m["record_id"]] = bool(r["state"]["record"].get("abstract"))
jr = []
for f in glob.glob(str(ROOT / "results/requests__review-criteria__record-title+abstract__label-abstract_else_final__val/typesafe_jev-1.14/*.jsonl")):
    rid = Path(f).stem
    for line in open(f):
        d = json.loads(line)
        u = d["response"]["usage"]
        jr.append({"review": rid, "has_abs": has_abs[rid, d["record_id"]], "cost": u["cost"], "tok": u["input_tokens"],
                   "ts": int(d["response"]["id"].split("-")[2])})
jr = pd.DataFrame(jr)
span = jr.groupby("review").ts.agg(lambda s: s.max() - s.min() + 1).sum()
jev_rps = len(jr) / span
c_abs, c_title = jr[jr.has_abs].cost.mean(), jr[~jr.has_abs].cost.mean()
jev_usd = ABS * c_abs + TITLE * c_title
jev_h = PUBMED / jev_rps / 3600

tc = [{"model": "Jev zero-shot (OpenRouter API)", "hardware": "API, 16 parallel requests",
       "rec_per_s_with_abstract": round(jev_rps), "rec_per_s_title_only": round(jev_rps),
       "hours_one_pass": round(jev_h), "days_one_pass": round(jev_h / 24, 1),
       "usd_one_pass": round(jev_usd), "usd_one_pass_low": round(jev_usd), "usd_one_pass_high": round(jev_usd),
       "electricity_eur_own_gpu": None,
       "note": f"${c_abs * 1e6:.0f} / ${c_title * 1e6:.0f} per 1M records (with abstract / title only), "
               f"{jr[jr.has_abs].tok.mean():.0f} / {jr[~jr.has_abs].tok.mean():.0f} input tokens; $0.042 per 1M input tokens; "
               "rate observed on val with 16 workers, API rate limits not tested"}]
for name, ra, rt, note in (("Qwen3.5-0.8B decision model (vLLM bf16)", 133, 191, ""),
                           ("Qwen3.5-4B decision model (vLLM bf16)", 26, 39, ""),
                           ("Qwen3.5-4B decision model (vLLM FP8, not validated)", 40, 61, "FP8 kept MAP on a 5k sample only")):
    h = ABS / ra / 3600 + TITLE / rt / 3600
    tc.append({"model": name, "hardware": "1x RTX PRO 6000 Blackwell 96 GB",
               "rec_per_s_with_abstract": round(ra, 1), "rec_per_s_title_only": round(rt, 1),
               "hours_one_pass": round(h), "days_one_pass": round(h / 24, 1),
               "usd_one_pass": round(h * GPU_USD_H), "usd_one_pass_low": round(h * GPU_USD_H_LO),
               "usd_one_pass_high": round(h * GPU_USD_H_HI),
               "electricity_eur_own_gpu": round(h * GPU_KW * EUR_KWH),
               "note": (note + "; " if note else "") + f"cloud ${GPU_USD_H}/GPU-h median (range {GPU_USD_H_LO}-{GPU_USD_H_HI}); "
                       f"own GPU: {GPU_KW} kW x EUR {EUR_KWH}/kWh, hardware not counted; time halves with 2 GPUs"})
tc = pd.DataFrame(tc)
tc.to_csv(OUT / "pubmed_time_cost.csv", index=False)

# Flagged records on a PubMed pass at the 95%-sensitivity threshold.
# Upper estimate: specificity on the CLEF candidate sets (Boolean-search hits = hard negatives) applied to all of PubMed.
# 4B only: specificity on records scored against an unrelated review's criteria (closer to most of PubMed).
fl = []
for _, r in ops.iterrows():
    row = {"model": r.model, "threshold": round(r.threshold, 3), "sens_pooled_abs": round(r.sens_pooled_abs, 1),
           "spec_pooled_abs_clef": round(r.spec_pooled_abs, 2),
           "flagged_pubmed_upper_from_clef_spec": int(round((1 - r.spec_pooled_abs / 100) * PUBMED, -3))}
    if "offtopic_spec_pct_4b" in r and not pd.isna(r.get("offtopic_spec_pct_4b")):
        row["offtopic_spec_4b"] = r.offtopic_spec_pct_4b
        row["flagged_pubmed_from_offtopic_spec"] = int(round((1 - r.offtopic_spec_pct_4b / 100) * PUBMED, -3))
    fl.append(row)
pd.DataFrame(fl).to_csv(OUT / "pubmed_flagged.csv", index=False)

# ---------------------------------------------------------------- test set: Jev vs LGAR (numbers from FINDINGS.md)
pd.DataFrame([
    {"system": "BM25 (review title)", "input": "-", "MAP_abs": 22.3, "MAP_content": 17.0, "WSS95_abs": 33.3, "WSS95_content": 43.6,
     "TNR95_abs": 39.5, "TNR95_content": 49.5, "usd_full_benchmark": 0, "source": "FINDINGS entry 1"},
    {"system": "Fine-tuned BioBERT", "input": "LGAR paper", "MAP_abs": 45.9, "source": "LGAR paper, same 20 reviews"},
    {"system": "LGAR (LLM-based ranking)", "input": "LGAR criteria", "MAP_abs": 56.8, "source": "LGAR paper, same 20 reviews; their labels/records may differ slightly"},
    {"system": "Jev zero-shot", "input": "LGAR input: title + research questions + criteria", "MAP_abs": 57.9, "MAP_content": 60.7,
     "WSS95_abs": 66.3, "WSS95_content": 81.0, "TNR95_abs": 74.7, "TNR95_content": 88.3, "usd_full_benchmark": 1.80, "source": "FINDINGS entry 1"},
    {"system": "Jev zero-shot", "input": "Review title + review abstract without results (best)", "MAP_abs": 61.2, "MAP_content": 70.6,
     "WSS95_abs": 68.1, "WSS95_content": 82.9, "TNR95_abs": 76.8, "TNR95_content": 90.4, "usd_full_benchmark": 2.06, "source": "FINDINGS entry 3"},
]).to_csv(OUT / "jev_vs_lgar_test.csv", index=False)


# ---------------------------------------------------------------- sensitivity / specificity for clinicians
# One global threshold per model (same for every review). Two ways to set it:
#   in-sample: the threshold reaching the target pooled abstract-level sensitivity on the same reviews (optimistic)
#   leave-one-review-out (LOO): threshold set on the other reviews, applied to the held-out one, i.e. what a
#   threshold fixed in advance gives on a new review. Main numbers for the slides.
# Targets refer to abstract-level labels; content-level (finally included studies) is reported at the same threshold.
TARGETS = (90, 95, 97, 99)


def thr_for(df, target):
    p = np.sort(df.loc[df.label_abstract == 1, "p"].values)
    return p[int(np.floor((1 - target / 100) * len(p)))]


def counts(g, t):
    pred = g.p >= t
    out = {}
    for level, tag in LEVELS.items():
        y = g[f"label_{level}"] == 1
        out |= {f"tp_{tag}": (pred & y).sum(), f"fn_{tag}": (~pred & y).sum(),
                f"tn_{tag}": (~pred & ~y).sum(), f"fp_{tag}": (pred & ~y).sum()}
    return out | {"n": len(g), "flagged": pred.sum()}


def summarise(c):
    """c: per-review count table -> pooled sens / spec in percent."""
    s = c.sum()
    return {"sens_abs": 100 * s.tp_abs / (s.tp_abs + s.fn_abs), "sens_content": 100 * s.tp_content / (s.tp_content + s.fn_content),
            "spec_abs": 100 * s.tn_abs / (s.tn_abs + s.fp_abs), "spec_content": 100 * s.tn_content / (s.tn_content + s.fp_content),
            "flagged_pct": 100 * s.flagged / s.n}


def loo_counts(df, target):
    rows = {}
    for rid, g in df.groupby("review_id"):
        t = thr_for(df[df.review_id != rid], target)
        rows[rid] = counts(g, t) | {"threshold": t}
    return pd.DataFrame(rows).T


def boot_ci(c, key, n=2000):
    vals = [summarise(c.iloc[np.random.default_rng(i).integers(0, len(c), len(c))])[key] for i in range(n)]
    return np.nanpercentile(vals, 2.5), np.nanpercentile(vals, 97.5)


def to_val_cols(rec, col):
    return rec.rename(columns={"review": "review_id", "pmid": "record_id", "label_abs": "label_abstract",
                               "label_content": "label_final", col: "p"})[["review_id", "record_id", "p", "label_abstract", "label_final"]]


# test set (20 reviews): Jev with LGAR input and with the best input, BM25; from the response caches
test_rec, crit = S.load_records()
test_rec = S.add_bm25(test_rec, crit)
test_rec = S.add_scores(test_rec, S.out_dir("baseline"), "jev_lgar")
test_rec = S.add_scores(test_rec, S.out_dir("review_title_abstract_no_results"), "jev_best")

SS_MODELS = {  # (dataset, model) -> list of score sets (several = seeds, results averaged)
    ("val", "BM25"): [bm25_df()],
    ("val", "Qwen3.5-0.8B distilled"): [kd1],
    ("val", "Qwen3.5-4B fine-tuned"): [q4b],
    ("val", "Jev zero-shot"): [jev_df()],
    ("test", "BM25"): [to_val_cols(test_rec, "bm25")],
    ("test", "Jev zero-shot (LGAR input)"): [to_val_cols(test_rec, "jev_lgar")],
    ("test", "Jev zero-shot (review abstract input - best)"): [to_val_cols(test_rec, "jev_best")],
}

tgt_rows, loo_rows, per_rev = [], [], []
for (ds, name), dfs in SS_MODELS.items():
    for target in TARGETS:
        ins, loo, ci = [], [], []
        for d in dfs:
            t = thr_for(d, target)
            ins.append({"threshold": t, **summarise(pd.DataFrame([counts(g, t) for _, g in d.groupby("review_id")]))})
            c = loo_counts(d, target)
            tot = c.sum()
            loo.append(summarise(c) | {"includes_abs": tot.tp_abs + tot.fn_abs, "missed_abs": tot.fn_abs,
                                       "includes_content": tot.tp_content + tot.fn_content, "missed_content": tot.fn_content})
            if target == 95:
                ci.append({k: boot_ci(c, k) for k in ("sens_abs", "sens_content", "spec_abs")})
                per_rev.append(c.assign(dataset=ds, model=name))
        tgt_rows.append({"dataset": ds, "model": name, "target_sens_abs": target, **pd.DataFrame(ins).mean().round(3).to_dict()})
        row = {"dataset": ds, "model": name, "target_sens_abs": target, **pd.DataFrame(loo).mean().round(1).to_dict()}
        if ci:
            for k in ("sens_abs", "sens_content", "spec_abs"):
                row[f"{k}_ci_low"] = round(np.mean([c[k][0] for c in ci]), 1)
                row[f"{k}_ci_high"] = round(np.mean([c[k][1] for c in ci]), 1)
        loo_rows.append(row)

for df_, f in ((tgt_rows, "sens_spec_in_sample.csv"), (loo_rows, "sens_spec_loo.csv")):
    pd.DataFrame(df_).round(2).to_csv(OUT / f, index=False)

# per review at the LOO 95% threshold
pr = pd.concat(per_rev).reset_index(names="review")
pr = pr[~pr.duplicated(["dataset", "model", "review"])]
pr["includes_abs"] = pr.tp_abs + pr.fn_abs
pr["includes_content"] = pr.tp_content + pr.fn_content
pr["sens_abs"] = (100 * pr.tp_abs / pr.includes_abs.replace(0, np.nan)).round(1)
pr["sens_content"] = (100 * pr.tp_content / pr.includes_content.replace(0, np.nan)).round(1)
pr["spec_abs"] = (100 * pr.tn_abs / (pr.tn_abs + pr.fp_abs)).round(1)
pr["flagged_pct"] = (100 * pr.flagged / pr.n).round(1)
pr[["dataset", "model", "review", "n", "includes_abs", "includes_content", "threshold", "tp_abs", "fn_abs",
    "tp_content", "fn_content", "sens_abs", "sens_content", "spec_abs", "flagged_pct"]].to_csv(OUT / "sens_spec_per_review.csv", index=False)

# natural frequencies: per 10,000 candidate records at the pooled prevalence of each dataset, LOO 95% threshold
nf = []
for r in loo_rows:
    if r["target_sens_abs"] != 95:
        continue
    d = SS_MODELS[r["dataset"], r["model"]][0]
    prev, prev_c = d.label_abstract.mean(), d.label_final.mean()
    inc, irr, inc_c = 10_000 * prev, 10_000 * (1 - prev), 10_000 * prev_c
    nf.append({"dataset": r["dataset"], "model": r["model"], "prevalence_abs_pct": round(100 * prev, 2),
               "includes_per_10k": round(inc), "includes_found": round(inc * r["sens_abs"] / 100),
               "includes_missed": round(inc * (1 - r["sens_abs"] / 100)),
               "irrelevant_per_10k": round(irr), "irrelevant_excluded": round(irr * r["spec_abs"] / 100),
               "irrelevant_still_to_read": round(irr * (1 - r["spec_abs"] / 100)),
               "total_to_read": round(inc * r["sens_abs"] / 100 + irr * (1 - r["spec_abs"] / 100)),
               "final_includes_per_10k": round(inc_c, 1), "final_includes_found": round(inc_c * r["sens_content"] / 100, 1),
               "final_includes_missed": round(inc_c * (1 - r["sens_content"] / 100), 1)})
pd.DataFrame(nf).to_csv(OUT / "natural_frequencies.csv", index=False)

# ---------------------------------------------------------------- 95% CIs for MAP (and WSS@95%)
# Percentile bootstrap over reviews (5,000 resamples), on the per-review values that are macro-averaged.
def ci(vals, n=5000):
    v = np.asarray(vals, dtype=float)
    bs = [v[np.random.default_rng(i).integers(0, len(v), len(v))].mean() for i in range(n)]
    return round(v.mean(), 1), round(np.percentile(bs, 2.5), 1), round(np.percentile(bs, 97.5), 1)


ci_rows = []
for (level, name), m in per.items():
    for metric in ("MAP", "WSS@95%"):
        est, lo, hi = ci(100 * m[metric].values)
        ci_rows.append({"dataset": "val", "model": name, "labels": LEVELS[level], "metric": metric,
                        "value": est, "ci_low": lo, "ci_high": hi, "reviews": len(m)})
TEST_MODELS = {"BM25 (review title as query)": ("bm25", ("pmid",)),
               "Jev zero-shot (LGAR input)": ("jev_lgar", ("bm25", "pmid")),
               "Jev zero-shot (review abstract input - best)": ("jev_best", ("bm25", "pmid"))}
for name, (col, tb) in TEST_MODELS.items():
    for label, tag in (("label_abs", "abs"), ("label_content", "content")):
        pr_ = []
        for _, g in test_rec.groupby("review"):
            m = S.metrics(g.sort_values([col, *tb], ascending=[False] + [t == "pmid" for t in tb])[label])
            if m:
                pr_.append(m)
        pr_ = pd.DataFrame(pr_)
        for metric in ("MAP", "WSS@95%"):
            est, lo, hi = ci(100 * pr_[metric].values)
            ci_rows.append({"dataset": "test", "model": name, "labels": tag, "metric": metric,
                            "value": est, "ci_low": lo, "ci_high": hi, "reviews": len(pr_)})
pd.DataFrame(ci_rows).to_csv(OUT / "map_ci.csv", index=False)

pd.set_option("display.width", 250, "display.max_columns", 30)
for f in sorted(OUT.glob("*.csv")):
    print(f"\n== {f.name}\n", pd.read_csv(f).to_string(index=False))
print(f"\nJev observed rate {jev_rps:.1f} rec/s; val records with abstract {jr.has_abs.mean():.1%}")
