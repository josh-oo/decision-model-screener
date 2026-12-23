"""Combine criterion-question answers (scripts/critq_score.py) into one score per record and compare with the untrained
single-question baseline on the same val records.

  .venv/bin/python scripts/critq_report.py QUESTIONS.json [--run base_9B_seed0]

Rules (fixed 2026-12-02 before any scoring): A = prod(include) - max(exclude) (main), B = prod(include) * prod(1 -
exclude), C = mean over questions of p (include) and 1 - p (exclude) (Akinseloyin et al. 2024 average), D = A without
outcome and detail questions. Ranking ties by record_id (release/screener/metrics.py). Split fixed before scoring: the
9 reviews at even positions of the sorted list are for error analysis, the other 8 are only reported.
"""
import argparse, json, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "release"))
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from paired_bootstrap import paired  # noqa: E402
from screener import metrics  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("questions")
ap.add_argument("--run", default="base_9B_seed0")
args = ap.parse_args()

Q = {k: v for k, v in json.loads(Path(args.questions).read_text()).items() if not k.startswith("_")}
reviews = sorted(Q)
DIAG = set(reviews[0::2])
ans = pd.read_json(ROOT / "runs/critq" / args.run / "answers.jsonl", lines=True).drop_duplicates(
    ["record_id", "question"], keep="last").set_index(["record_id", "question"]).p_yes
base = pd.read_json(ROOT / "runs/final" / args.run / "vllm/val_scores.jsonl", lines=True)

recs = []
for rid in reviews:
    b = base[base.review_id == rid]
    P = pd.DataFrame({q: ans.reindex(list(zip(b.record_id, [q] * len(b)))).values for _, _, q in Q[rid]},
                     index=b.record_id.values)
    assert P.notna().all().all(), f"{rid}: missing answers"
    inc = [q for t, _, q in Q[rid] if t == "include"]
    exc = [q for t, _, q in Q[rid] if t == "exclude"]
    core = {q for t, s, q in Q[rid] if s not in ("outcome", "detail")}
    mx = lambda cols: P[cols].max(axis=1) if cols else 0.0  # noqa: E731
    sc = {"A": P[inc].prod(axis=1) - mx(exc),
          "B": P[inc].prod(axis=1) * (1 - P[exc]).prod(axis=1),
          "C": pd.concat([P[inc], 1 - P[exc]], axis=1).mean(axis=1),
          "D": P[[q for q in inc if q in core]].prod(axis=1) - mx([q for q in exc if q in core])}
    for k, v in sc.items():
        recs.append(b.assign(rule=k, p=v.values))
    recs.append(b.assign(rule="single"))
scores = pd.concat(recs)
pr = pd.concat([metrics.per_review(g).assign(rule=k) for k, g in scores.groupby("rule")])
pr["half"] = np.where(pr.review_id.isin(DIAG), "diag9", "check8")
out = ROOT / "results/critq" / Path(args.questions).stem
out.mkdir(parents=True, exist_ok=True)
pr.to_csv(out / "per_review.csv", index=False)
for half in ("all17", "diag9", "check8"):
    s = pr if half == "all17" else pr[pr.half == half]
    t = s[s.metric.isin(["MAP", "WSS@95%"])].pivot_table(index="rule", columns=["level", "metric"], values="value").round(1)
    print(f"\n== {half} ({s.review_id.nunique()} reviews)\n{t.to_string()}")
for k in "ABCD":
    d = paired(pr[pr.rule == k], pr[pr.rule == "single"]).loc[("abstract", "MAP")]
    print(f"rule {k} - single, MAP abs all17: {d['A-B']} [{d['CI low']}, {d['CI high']}], better {d['A>B']}")
