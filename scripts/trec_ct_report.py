"""TREC CT report: decision models vs rerankers on the judged pairs (design: paper/NOTES.md, 2026-12-01).

  .venv/bin/python scripts/trec_ct_report.py [--year 2022]

Test year 2022 only (user, 2026-12-01); nothing is chosen on 2021.

Reads runs/trec_ct/<name>/<year>_scores.jsonl. Per topic, then mean over topics:
- AUROC eligible vs excluded among relevant pairs (MAIN; topics with both classes). Decision: p_el / (p_el + p_ex).
- AUROC relevant (eligible or excluded) vs not relevant. Decision: 1 - p_not_relevant.
- NDCG@10 over the judged pairs, gains 2 / 1 / 0. Decision ranks by 2 p_el + p_ex.
- P@10 eligible. Decision ranks by p_el.
Rerankers: their single score for all four; both fixed instructions are reported as separate rows (no selection).
Fine-tuned 0.8B and 0.6B: per-topic values averaged over seeds 1-3. Paired bootstrap over topics (2,000 resamples).
Writes results/trec_ct/{summary,paired}_<year>.csv and report_<year>.md.
"""
import argparse, json
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
RUNS, OUT = ROOT / "runs/trec_ct", ROOT / "results/trec_ct"
DEC = {"untrained 0.8B": ["dec_base_0.8B"], "untrained 4B": ["dec_base_4B"], "untrained 9B": ["dec_base_9B"],
       "fine-tuned 0.8B": [f"dec_ft_0.8B_seed{s}" for s in (1, 2, 3)], "fine-tuned 4B": ["dec_ft_4B"],
       "fine-tuned 9B": ["dec_ft_9B"],
       # ablation (2026-12-01): stage 2 = DTA + TREC CT 2021 (rows/dta_trec), 0.8B seeds 1-3
       "fine-tuned+TREC 0.8B": [f"dec_ft_trec_0.8B_seed{s}" for s in (1, 2, 3)]}
RR = {"reranker zero-shot 0.6B": ["rr_zs_0.6B"], "reranker zero-shot 4B": ["rr_zs_4B"],
      "reranker zero-shot 8B": ["rr_zs_8B"], "reranker fine-tuned 0.6B": [f"rr_ft_0.6B_seed{s}" for s in (1, 2, 3)],
      "reranker fine-tuned 4B": ["rr_ft_4B"], "reranker fine-tuned 8B": ["rr_ft_8B"],
      "reranker fine-tuned+TREC 0.6B": [f"rr_ft_trec_0.6B_seed{s}" for s in (1, 2, 3)]}
TASKS = ("relevant", "eligible")
PAIRS = [(a, f"{b} [{t}]") for a, b in
         [("fine-tuned 0.8B", "reranker fine-tuned 0.6B"), ("fine-tuned 4B", "reranker fine-tuned 4B"),
          ("fine-tuned 9B", "reranker fine-tuned 8B"), ("untrained 0.8B", "reranker zero-shot 0.6B"),
          ("untrained 4B", "reranker zero-shot 4B"), ("untrained 9B", "reranker zero-shot 8B"),
          ("fine-tuned+TREC 0.8B", "reranker fine-tuned+TREC 0.6B")] for t in TASKS]
PAIRS += [("fine-tuned+TREC 0.8B", "fine-tuned 0.8B")] + [
    (f"reranker fine-tuned+TREC 0.6B [{t}]", f"reranker fine-tuned 0.6B [{t}]") for t in TASKS]
METRICS = ["AUROC eligible vs excluded", "AUROC relevant vs not", "NDCG@10", "P@10 eligible"]
GAIN = {"eligible": 2, "excluded": 1, "not relevant": 0}


def auroc(pos, score):
    pos = np.asarray(pos, bool)
    n1, n0 = pos.sum(), (~pos).sum()
    if n1 == 0 or n0 == 0:
        return np.nan
    r = pd.Series(score).rank().to_numpy()
    return (r[pos].sum() - n1 * (n1 + 1) / 2) / (n1 * n0)


def ndcg10(gains, score):
    g = np.asarray(gains, float)[np.argsort(-np.asarray(score), kind="stable")][:10]
    ideal = np.sort(np.asarray(gains, float))[::-1][:10]
    disc = 1 / np.log2(np.arange(2, 12))
    return (g * disc[:len(g)]).sum() / (ideal * disc[:len(ideal)]).sum() if ideal.sum() > 0 else np.nan


def per_topic(d, decision):
    rows = []
    for t, g in d.groupby("topic"):
        if decision:
            el_ex = g.p_eligible / (g.p_eligible + g.p_excluded)
            rel, gain_s, el_s = 1 - g.p_not_relevant, 2 * g.p_eligible + g.p_excluded, g.p_eligible
        else:
            el_ex = rel = gain_s = el_s = g.p
        relv = g.label != "not relevant"
        top = np.argsort(-el_s.to_numpy(), kind="stable")[:10]
        rows.append({"topic": t,
                     "AUROC eligible vs excluded": auroc(g.label[relv] == "eligible", el_ex[relv]),
                     "AUROC relevant vs not": auroc(relv, rel),
                     "NDCG@10": ndcg10(g.label.map(GAIN), gain_s),
                     "P@10 eligible": (g.label.to_numpy()[top] == "eligible").mean()})
    return pd.DataFrame(rows).set_index("topic")


def load(names, decision, year):
    frames = [per_topic(pd.read_json(RUNS / n / f"{year}_scores.jsonl", lines=True, dtype={"topic": str}), decision)
              for n in names]
    return sum(frames) / len(frames)


ap = argparse.ArgumentParser()
ap.add_argument("--year", default="2022")
args = ap.parse_args()
OUT.mkdir(parents=True, exist_ok=True)

per = {}
for k, v in DEC.items():
    if all((RUNS / n / f"{args.year}_scores.jsonl").exists() for n in v):
        per[k] = load(v, True, args.year)
for k, v in RR.items():
    for task in TASKS:
        if all((RUNS / f"{n}_{task}" / f"{args.year}_scores.jsonl").exists() for n in v):
            per[f"{k} [{task}]"] = load([f"{n}_{task}" for n in v], False, args.year)

summary = pd.DataFrame({k: v.mean() for k, v in per.items()}).T.mul(100).round(1)
summary["topics (el. vs ex.)"] = [int(v["AUROC eligible vs excluded"].notna().sum()) for v in per.values()]
rng = np.random.default_rng(0)
paired = []
for a, b in PAIRS:
    if a not in per or b not in per:
        continue
    for m in METRICS:
        d = (per[a][m] - per[b][m]).dropna().to_numpy()
        bs = [rng.choice(d, len(d)).mean() for _ in range(2000)]
        paired.append({"A": a, "B": b, "metric": m, "A-B": round(100 * d.mean(), 1),
                       "CI low": round(100 * np.percentile(bs, 2.5), 1),
                       "CI high": round(100 * np.percentile(bs, 97.5), 1), "A>B topics": f"{(d > 0).sum()}/{len(d)}"})
paired = pd.DataFrame(paired)

# Paper (user 2026-12-03: appendix section "where a decision model does better"): main metric only, decision model vs
# the same-size reranker in the same training state (untrained vs zero-shot, fine-tuned vs fine-tuned), both reranker
# instructions; paired randomization test over topics, Holm over these 12 tests (3 sizes x 2 states x 2 instructions).
# Writes paper_tests_<year>.csv and paper_rows_<year>.tex (decision rows, reranker rows with the eligibility
# instruction = the main reranker row fixed before scoring, paper/NOTES.md 2026-12-01; relevance instruction in the text).
import sys  # noqa: E402
sys.path.insert(0, str(ROOT / "release"))
from screener.metrics import holm, randomization_p  # noqa: E402
MAIN = "AUROC eligible vs excluded"
SIZES = [("0.8B", "0.6B"), ("4B", "4B"), ("9B", "8B")]
tests = []
for state_d, state_r in (("untrained", "reranker zero-shot"), ("fine-tuned", "reranker fine-tuned")):
    for sd, sr in SIZES:
        for t in TASKS:
            a, b = f"{state_d} {sd}", f"{state_r} {sr} [{t}]"
            if a in per and b in per:
                d = (per[a][MAIN] - per[b][MAIN]).dropna()
                tests.append({"A": a, "B": b, "A-B": round(100 * d.mean(), 1), "A>B": f"{(d > 0).sum()}/{len(d)}",
                              "p": randomization_p(d.values)})
tests = pd.DataFrame(tests)
if len(tests):
    tests["p Holm"] = holm(tests.p)
    tests[["p", "p Holm"]] = tests[["p", "p Holm"]].round(4)
    tests.to_csv(OUT / f"paper_tests_{args.year}.csv", index=False)
    lines = []
    for i, (sd, sr) in enumerate(SIZES):
        if i:
            lines.append(r"    \midrule")
        for name, label in ((f"reranker zero-shot {sr} [eligible]", f"Reranker-{sr}"),
                            (f"reranker fine-tuned {sr} [eligible]", r"\quad fine-tuned"),
                            (f"untrained {sd}", f"OneJev-{sd}"), (f"fine-tuned {sd}", r"\quad fine-tuned")):
            if name in summary.index:
                r = summary.loc[name]
                lines.append(f"    {label} & " + " & ".join(f"{r[m]:.1f}" for m in METRICS) + r" \\")
    (OUT / f"paper_rows_{args.year}.tex").write_text("\n".join(lines) + "\n")
    print(tests.to_string(index=False))
summary.to_csv(OUT / f"summary_{args.year}.csv")
paired.to_csv(OUT / f"paired_{args.year}.csv", index=False)
with open(OUT / f"report_{args.year}.md", "w") as f:
    f.write(f"# TREC CT {args.year}: decision models vs rerankers (judged pairs)\n\nWritten by "
            "scripts/trec_ct_report.py. Labels: TREC assessors (eligible / excluded / not relevant). Mean over topics; "
            "fine-tuned 0.8B and 0.6B = mean of 3 seeds. Rerankers: one row per fixed "
            "instruction [relevant / eligible], none selected.\n\n" + summary.to_markdown() + "\n\n## Paired (95% bootstrap CI over topics)\n\n"
            + (paired.to_markdown(index=False) if len(paired) else "(none yet)") + "\n")
print((OUT / f"report_{args.year}.md").read_text())
