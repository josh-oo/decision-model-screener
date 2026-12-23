"""Compare criterion-question sets on the CLEF val reviews for one judge (rule B), with the judge's single question.

  .venv/bin/python scripts/critq_compare.py --run base_0.8B_seed0 --sets gepa_cleaned gepa_cleaned_contrast [--vs gepa_cleaned]

Sets = results/critq/questions_<name>.json. Rule B: prod(P include) * prod(1 - P exclude), ranking ties by record_id.
Only reviews where every set has all answers are used (partial runs: the count is printed). Paired differences against
--vs (default: the first set), 95% bootstrap CI over reviews (paired_bootstrap.paired).
Writes results/critq/compare_<run>.csv (per review).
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
ap.add_argument("--run", default="base_9B_seed0")
ap.add_argument("--sets", nargs="+", required=True)
ap.add_argument("--vs", default=None)
ap.add_argument("--split", default="val", choices=["val", "test", "test_other"])
ap.add_argument("--runs", default="runs/final", help="runs dir that holds <run>/vllm/<split>_scores.jsonl")
ap.add_argument("--cache-name", default=None, help="answer cache under runs/critq/ (default: the run name)")
ap.add_argument("--mean", action="store_true", help="also the mean over questions (rule <set>_mean)")
args = ap.parse_args()

ans = pd.read_json(ROOT / f"runs/critq/{args.cache_name or args.run}/answers.jsonl", lines=True).drop_duplicates(
    ["record_id", "question"], keep="last").set_index(["record_id", "question"]).p_yes
base = pd.read_json(ROOT / args.runs / args.run / f"vllm/{args.split}_scores.jsonl", lines=True)
revs = sorted(base.review_id.unique())
diag = set(revs[0::2])
sets = {s: {r: v for r, v in json.loads((ROOT / f"results/critq/questions_{s}.json").read_text()).items()
            if not r.startswith("_")} for s in args.sets}
recs, done = [], []
for rid in revs:
    b = base[base.review_id == rid]
    rr = []
    for name, Q in sets.items():
        P = pd.DataFrame({q: ans.reindex(list(zip(b.record_id, [q] * len(b)))).values for _, _, q in Q[rid]},
                         index=b.record_id.values)
        if P.isna().any().any():
            rr = None
            break
        inc = [q for t, _, q in Q[rid] if t == "include"]
        exc = [q for t, _, q in Q[rid] if t == "exclude"]
        rr.append(b.assign(rule=name, p=(P[inc].prod(axis=1) * (1 - P[exc]).prod(axis=1)).values))
        if args.mean:  # mean over questions (exclude answers as 1 - p): Akinseloyin et al.'s combination
            rr.append(b.assign(rule=name + "_mean", p=pd.concat([P[inc], 1 - P[exc]], axis=1).mean(axis=1).values))
    if rr is not None:
        done.append(rid)
        recs += rr + [b.assign(rule="single")]
print(f"{args.run}: {len(done)} of {len(revs)} reviews complete" + (f"; missing {sorted(set(revs) - set(done))}" if len(done) < len(revs) else ""))
pr = pd.concat([metrics.per_review(g).assign(rule=k) for k, g in pd.concat(recs).groupby("rule")])
pr["half"] = np.where(pr.review_id.isin(diag), "diag9", "check8")
pr.to_csv(ROOT / f"results/critq/compare_{args.cache_name or args.run}_{args.split}.csv", index=False)
t = pr[pr.metric.isin(["MAP", "WSS@95%"])]
print(t.pivot_table(index="rule", columns=["level", "metric"], values="value").round(1).join(
    t[t.level == "abstract"].pivot_table(index="rule", columns=["half", "metric"], values="value").round(1)).to_string())
ref = args.vs or args.sets[0]
for a in [s for s in sorted(pr.rule.unique()) if s != ref]:
    d = paired(pr[pr.rule == a], pr[pr.rule == ref])
    for lv in ("abstract", "final"):
        m, w = d.loc[(lv, "MAP")], d.loc[(lv, "WSS@95%")]
        print(f"{a} - {ref}  {lv:8s} MAP {m['A-B']:+5.1f} [{m['CI low']:+.1f}, {m['CI high']:+.1f}] {m['A>B']:>5s}   "
              f"WSS@95% {w['A-B']:+5.1f} [{w['CI low']:+.1f}, {w['CI high']:+.1f}] {w['A>B']:>5s}")
