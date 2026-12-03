"""Can a cheaper model stand in for the untrained 9B as the judge of criterion-question sets? (val, rule B)

  .venv/bin/python scripts/critq_proxy.py RUN [RUN ...]

Reference = base_9B_seed0. Question sets: v1, v1 without outcome questions, v2, Haiku; plus each model's own single
question (runs/final/<run>/vllm/val_scores.jsonl). Pass criterion, fixed 2026-12-02 before the first proxy was scored:
(1) the same order of the sets by MAP abs as the 9B and (2) Spearman >= 0.6 over the 17 reviews between the per-review
MAP abs differences (haiku - v2) and (v2 - single) of the proxy and of the 9B.
Writes results/critq/proxy_<run>_per_review.csv.
"""
import json, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "release"))
import pandas as pd  # noqa: E402
from screener import metrics  # noqa: E402


def load(k):
    return {r: v for r, v in json.loads((ROOT / f"results/critq/questions_{k}.json").read_text()).items() if not r.startswith("_")}


SETS = {"v1 B": (load("v1"), lambda t, s: True), "v1 B no outcome": (load("v1"), lambda t, s: s != "outcome"),
        "v2 B": (load("v2"), lambda t, s: True), "haiku B": (load("haiku"), lambda t, s: True)}
OPTIONAL = {"haiku p2 B": "haiku_p2", "gepa B": "gepa_p1seed"}  # added when every answer of the judge exists


def map_abs(run):
    ans = pd.read_json(ROOT / f"runs/critq/{run}/answers.jsonl", lines=True).drop_duplicates(
        ["record_id", "question"], keep="last").set_index(["record_id", "question"]).p_yes
    base = pd.read_json(ROOT / f"runs/final/{run}/vllm/val_scores.jsonl", lines=True)
    sets = dict(SETS)
    have = set(ans.index.get_level_values(1))  # questions this judge has answered (all records, by construction)
    for name, f in OPTIONAL.items():
        Q = load(f)
        if all(q in have for v in Q.values() for _, _, q in v):
            sets[name] = (Q, lambda t, s: True)
    recs = []
    for rid in sorted(SETS["v2 B"][0]):
        b = base[base.review_id == rid]
        for k, (Q, f) in sets.items():
            qs = [(t, q) for t, s, q in Q[rid] if f(t, s)]
            P = pd.DataFrame({q: ans.reindex(list(zip(b.record_id, [q] * len(b)))).values for _, q in qs}, index=b.record_id.values)
            assert P.notna().all().all(), (run, k, rid)
            inc = [q for t, q in qs if t == "include"]
            exc = [q for t, q in qs if t == "exclude"]
            recs.append(b.assign(rule=k, p=(P[inc].prod(axis=1) * (1 - P[exc]).prod(axis=1)).values))
        recs.append(b.assign(rule="single"))
    pr = pd.concat([metrics.per_review(g).assign(rule=k) for k, g in pd.concat(recs).groupby("rule")])
    pr.to_csv(ROOT / f"results/critq/proxy_{run}_per_review.csv", index=False)
    return pr[(pr.metric == "MAP") & (pr.level == "abstract")].pivot_table(index="review_id", columns="rule", values="value")


def spearman(x, y):
    return x.rank().corr(y.rank())


ref = map_abs("base_9B_seed0")
CORE = list(SETS) + ["single"]
order = lambda m: list(m[CORE].mean().sort_values(ascending=False).index)  # noqa: E731  (criterion: core sets only)
print("9B  :", "  ".join(f"{k} {v:.1f}" for k, v in ref.mean().sort_values(ascending=False).items()))
for run in sys.argv[1:]:
    m = map_abs(run)
    print(f"\n{run}:", "  ".join(f"{k} {v:.1f}" for k, v in m.mean().sort_values(ascending=False).items()))
    same = order(m) == order(ref)
    rho = {f"{x} - {y}": spearman(ref[x] - ref[y], m[x] - m[y]) for x, y in [("haiku B", "v2 B"), ("v2 B", "single")]}
    for x, y in [("haiku B", "v2 B"), ("v2 B", "single"), ("v1 B no outcome", "v1 B")]:
        print(f"  {x} - {y}: mean 9B {(ref[x] - ref[y]).mean():+.1f}, proxy {(m[x] - m[y]).mean():+.1f}, "
              f"Spearman {spearman(ref[x] - ref[y], m[x] - m[y]):+.2f}")
    print(f"  criterion: same order {same}; Spearman >= 0.6 {all(v >= 0.6 for v in rho.values())} -> "
          f"{'PASS' if same and all(v >= 0.6 for v in rho.values()) else 'FAIL'}")
