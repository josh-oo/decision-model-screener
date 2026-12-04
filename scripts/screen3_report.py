"""Three-option screening (include / unclear / exclude) vs the binary question, same frozen models, val (design:
paper/NOTES.md 2026-12-03; scores: scripts/screen3_score.py).

  .venv/bin/python scripts/screen3_report.py

Per model, on the same records (17 val reviews; content level: reviews with content-level includes):
- binary: P(yes) of the binary row (runs/final/<run>/vllm/val_scores.jsonl), both levels;
- 3-option, ranking fixed in the design: abstract level by 1 - P(exclude), content level by P(include);
  also P(include) at the abstract level (shown, not a design ranking).
- AUROC content-level include vs abstract-only include among the abstract-level includes, per review with both, then
  mean over reviews: 3-option P(include) / (P(include) + P(unclear)) vs binary P(yes).
0.8B fine-tuned: per-review mean over seeds 1-3. Differences 3-option - binary: paired randomization test over the
reviews, Holm over every test in this report (tests.csv).
Reranker comparison (added 2026-12-04 after the 0.8B and 4B results were seen, as in the TREC CT check, FINDINGS 59):
the same AUROC from each Qwen3-Reranker's single P(yes) on val (runs/baselines/<rr>/vllm/val_scores.jsonl, the
screening instruction of Table tab:reranker), decision model (binary and 3-option) vs the reranker of the same size,
untrained vs zero-shot and fine-tuned vs fine-tuned; paired randomization test over reviews, Holm over these 12
(tests_reranker.csv). 0.6B fine-tuned: mean over seeds 1-3.
Both asked the three options (design paper/NOTES.md 2026-12-04, fixed before scoring): rerankers asked once per option,
softmax over the per-option log-odds (scripts/screen3_score_reranker.py, runs/screen3/rr_<name>/val_scores.jsonl);
same rankings and metrics as the decision models' 3-option rows; decision - reranker per size, untrained vs zero-shot
and fine-tuned vs fine-tuned, Holm over all these tests (tests_3opt_vs_reranker.csv, summary_3opt_reranker.csv).
Output: results/screen3/{summary.csv, tests.csv, tests_reranker.csv, per_review.csv, reranker_auroc.csv,
tests_3opt_vs_reranker.csv, summary_3opt_reranker.csv, statement_auroc.csv,
statement_auroc_per_review.csv}
Per-statement AUROC (added 2026-12-04 after the reranker scores were seen, exploratory): does each model's score follow
the statement? Appendix app:screen3, Table tab:screen3.
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "release"))
from screener.metrics import holm, per_review, randomization_p  # noqa: E402

OUT = ROOT / "results/screen3"
OUT.mkdir(parents=True, exist_ok=True)
FT = "{}_cochrane_lr0.0001_dta_cont_seed{}"
MODELS = {"untrained 0.8B": ["base_0.8B_seed0"], "fine-tuned 0.8B": [FT.format("0.8B", s) for s in (1, 2, 3)],
          "untrained 4B": ["base_4B_seed0"], "fine-tuned 4B": [FT.format("4B", 1)],
          "untrained 9B": ["base_9B_seed0"], "fine-tuned 9B": [FT.format("9B", 1)]}
METRICS = ["MAP", "WSS@95%", "TNR@95%"]


def auroc(pos, score):
    pos = np.asarray(pos, bool)
    n1, n0 = pos.sum(), (~pos).sum()
    if n1 == 0 or n0 == 0:
        return np.nan
    r = pd.Series(np.asarray(score)).rank().to_numpy()
    return 100 * (r[pos].sum() - n1 * (n1 + 1) / 2) / (n1 * n0)


def split_auroc(d, col):  # among abstract-level includes: content-level include vs abstract-only include
    a = d[d.label_abstract == 1]
    return pd.DataFrame([{"level": "abs-includes", "review_id": rid, "metric": "AUROC content vs abstract-only",
                          "value": auroc(g.label_final == 1, g[col])} for rid, g in a.groupby("review_id")]).dropna()


def one_run(run):
    b = pd.read_json(ROOT / f"runs/final/{run}/vllm/val_scores.jsonl", lines=True)
    t = pd.read_json(ROOT / f"runs/screen3/{run}/val_scores.jsonl", lines=True)
    m = b.merge(t[["record_id", "review_id", "p_include", "p_unclear", "p_exclude"]], on=["review_id", "record_id"])
    assert len(m) == len(b) == len(t), run
    m["p_split"] = m.p_include / (m.p_include + m.p_unclear)
    res = {"binary": pd.concat([per_review(m), split_auroc(m, "p")]),
           "3-option (design)": pd.concat([
               per_review(m.assign(p=1 - m.p_exclude)).query("level == 'abstract'"),
               per_review(m.assign(p=m.p_include)).query("level == 'final'"),
               split_auroc(m, "p_split")]),
           "3-option P(include)": per_review(m.assign(p=m.p_include)).query("level == 'abstract'")}
    share = m[["p_include", "p_unclear", "p_exclude"]].mean()
    return res, share


per, shares = [], {}
for name, runs in MODELS.items():
    if not all((ROOT / f"runs/screen3/{r}/val_scores.jsonl").exists() for r in runs):
        print("missing", name)
        continue
    outs = [one_run(r) for r in runs]
    shares[name] = sum(o[1] for o in outs) / len(outs)
    for fmt in outs[0][0]:
        d = pd.concat(o[0][fmt] for o in outs).groupby(["level", "review_id", "metric"], as_index=False).value.mean()
        per.append(d.assign(model=name, format=fmt))
per = pd.concat(per)
per = per[per.metric.isin(METRICS + ["AUROC content vs abstract-only"])]
per.to_csv(OUT / "per_review.csv", index=False)
summ = per.groupby(["model", "format", "level", "metric"], sort=False).value.mean().round(1).unstack(["level", "metric"])
summ.to_csv(OUT / "summary.csv")

tests = []
for name in per.model.unique():
    a = per[per.model == name]
    for (lvl, met), g in a[a.format == "3-option (design)"].groupby(["level", "metric"]):
        base = a[(a.format == "binary") & (a.level == lvl) & (a.metric == met)].set_index("review_id").value
        d = (g.set_index("review_id").value - base).dropna()
        tests.append({"model": name, "level": lvl, "metric": met, "n": len(d), "3opt-binary": round(d.mean(), 1),
                      "3opt>binary": f"{(d > 0).sum()}/{len(d)}", "p": randomization_p(d.values)})
tests = pd.DataFrame(tests)
tests["p Holm"] = holm(tests.p)
tests[["p", "p Holm"]] = tests[["p", "p Holm"]].round(4)
tests.to_csv(OUT / "tests.csv", index=False)
pd.set_option("display.width", 250)
print(summ.to_string())
print("mean option probabilities:\n", pd.DataFrame(shares).T.round(3).to_string())
print(tests.to_string(index=False))

RR = {"0.8B": {"untrained": ["qwen3-reranker-0.6b"], "fine-tuned": [f"qwen3-reranker-0.6b-ft-cont_seed{s}" for s in (1, 2, 3)]},
      "4B": {"untrained": ["qwen3-reranker-4b"], "fine-tuned": ["qwen3-reranker-4b-ft-cont_seed1"]},
      "9B": {"untrained": ["qwen3-reranker-8b"], "fine-tuned": ["qwen3-reranker-8b-ft-cont_seed1"]}}
rr_rows, rt = [], []
for size, kinds in RR.items():
    for kind, runs in kinds.items():
        a = pd.concat(split_auroc(pd.read_json(ROOT / f"runs/baselines/{r}/vllm/val_scores.jsonl", lines=True), "p")
                      for r in runs).groupby("review_id").value.mean()
        rr_rows.append({"size": size, "reranker": runs[0].rsplit("_seed", 1)[0], "kind": kind, "AUROC": round(a.mean(), 1)})
        sel = per[(per.model == f"{kind} {size}") & (per.metric == "AUROC content vs abstract-only")]
        for fmt in ("binary", "3-option (design)"):
            d = (sel[sel.format == fmt].set_index("review_id").value - a).dropna()
            rt.append({"size": size, "kind": kind, "format": fmt, "n": len(d), "decision": round(d.mean() + a[d.index].mean(), 1),
                       "reranker": round(a[d.index].mean(), 1), "decision-reranker": round(d.mean(), 1),
                       "decision>reranker": f"{(d > 0).sum()}/{len(d)}", "p": randomization_p(d.values)})
pd.DataFrame(rr_rows).to_csv(OUT / "reranker_auroc.csv", index=False)
rt = pd.DataFrame(rt)
rt["p Holm"] = holm(rt.p)
rt[["p", "p Holm"]] = rt[["p", "p Holm"]].round(4)
rt.to_csv(OUT / "tests_reranker.csv", index=False)
print(pd.DataFrame(rr_rows).to_string(index=False))
print(rt.to_string(index=False))


# --- both asked the three options (NOTES 2026-12-04) ---
RR3 = {"0.8B": {"untrained": ["reranker-0.6b"], "fine-tuned": [f"reranker-0.6b-ft-cont_seed{s}" for s in (1, 2, 3)]},
       "4B": {"untrained": ["reranker-4b"], "fine-tuned": ["reranker-4b-ft-cont_seed1"]},
       "9B": {"untrained": ["reranker-8b"], "fine-tuned": ["reranker-8b-ft-cont_seed1"]}}


def three(m):
    m = m.copy()
    m["p_split"] = m.p_include / (m.p_include + m.p_unclear)
    return pd.concat([per_review(m.assign(p=1 - m.p_exclude)).query("level == 'abstract'"),
                      per_review(m.assign(p=m.p_include)).query("level == 'final'"), split_auroc(m, "p_split")])


t3, rows3 = [], []
for size, kinds in RR3.items():
    for kind, runs in kinds.items():
        fs = [ROOT / f"runs/screen3/rr_{r}/val_scores.jsonl" for r in runs]
        if not all(f.exists() for f in fs):
            print("missing reranker 3-option", size, kind)
            continue
        ds = [pd.read_json(f, lines=True) for f in fs]
        assert all(len(d) == 27870 for d in ds)
        rr = pd.concat(three(d) for d in ds).groupby(["level", "review_id", "metric"], as_index=False).value.mean()
        rr = rr[rr.metric.isin(METRICS + ["AUROC content vs abstract-only"])]
        share = sum(d[["p_include", "p_unclear", "p_exclude"]].mean() for d in ds) / len(ds)
        dm = per[(per.model == f"{kind} {size}") & (per.format == "3-option (design)")]
        for (lvl, met), g in rr.groupby(["level", "metric"]):
            a = g.set_index("review_id").value
            b = dm[(dm.level == lvl) & (dm.metric == met)].set_index("review_id").value
            d = (b - a).dropna()
            rows3.append({"size": size, "kind": kind, "level": lvl, "metric": met, "reranker": round(a.mean(), 1),
                          "decision": round(b.mean(), 1)})
            t3.append({"size": size, "kind": kind, "level": lvl, "metric": met, "n": len(d),
                       "decision-reranker": round(d.mean(), 1), "decision>reranker": f"{(d > 0).sum()}/{len(d)}",
                       "p": randomization_p(d.values)})
        print("reranker", size, kind, "mean P(include/unclear/exclude)", share.round(3).to_dict())
if t3:
    t3 = pd.DataFrame(t3)
    t3["p Holm"] = holm(t3.p)
    t3[["p", "p Holm"]] = t3[["p", "p Holm"]].round(4)
    t3.to_csv(OUT / "tests_3opt_vs_reranker.csv", index=False)
    pd.DataFrame(rows3).to_csv(OUT / "summary_3opt_reranker.csv", index=False)
    print(pd.DataFrame(rows3).merge(t3).to_string(index=False))


# --- does the score follow the statement? (added 2026-12-04 after the reranker 3-option scores were seen; exploratory,
# val; appendix app:screen3). Per model and option: AUROC of abstract-level includes vs the rest by that option's score
# (decision model: its P(option) from one softmax; reranker: its P(yes) when asked that option's statement alone), per
# review, mean over seeds, then over the 17 val reviews. A model that follows the statement: include high, exclude low.
STMT = ["include", "unclear", "exclude"]
srows, sper = [], []
for size in RR3:
    for kind in ("untrained", "fine-tuned"):
        for fam, runs, col in (("reranker", RR3[size][kind], "yes_{}"), ("decision", MODELS[f"{kind} {size}"], "p_{}")):
            fs = [ROOT / (f"runs/screen3/rr_{r}/val_scores.jsonl" if fam == "reranker" else f"runs/screen3/{r}/val_scores.jsonl")
                  for r in runs]
            if not all(f.exists() for f in fs):
                continue
            pr = pd.concat(pd.DataFrame([{"review_id": rid, **{s: auroc(g.label_abstract == 1, g[col.format(s)]) for s in STMT}}
                                         for rid, g in pd.read_json(f, lines=True).groupby("review_id")]) for f in fs)
            pr = pr.groupby("review_id", as_index=False)[STMT].mean()
            name = runs[0].rsplit("_seed", 1)[0]
            sper.append(pr.assign(size=size, kind=kind, family=fam, model=name))
            srows.append({"size": size, "kind": kind, "family": fam, "model": name, "runs": len(fs), "reviews": len(pr),
                          **pr[STMT].mean().round(1).to_dict(),
                          "max spread per review": round((pr[STMT].max(axis=1) - pr[STMT].min(axis=1)).max(), 1),
                          "min include-exclude per review": round((pr.include - pr.exclude).min(), 1)})
if srows:
    pd.concat(sper).round(2).to_csv(OUT / "statement_auroc_per_review.csv", index=False)
    pd.DataFrame(srows).to_csv(OUT / "statement_auroc.csv", index=False)
    print(pd.DataFrame(srows).to_string(index=False))
