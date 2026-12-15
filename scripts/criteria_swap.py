"""Criteria swap for the frozen PicoJev models: do the scores depend on the selection criteria? (FINDINGS 82)

Entry 12 for the final models. Val only (17 reviews, 27,870 records), score-only, nothing chosen from it. Same rows,
records, question, labels and order as data/release/rows/benchmark/val; only state.review.criteria changes:
  data/release_swap/     the criteria of another val review (the derangement of entry 12: random, seed 0, no review
                         keeps its own; copied to results/criteria_swap/swap.json)
  data/release_nocrit/   an empty string
Metrics against each record's true labels for its own review.

  .venv/bin/python scripts/criteria_swap.py build
  bash runs/criteria-swap.sh                         # vLLM, runs/final/<run>/vllm_{swap,nocrit}/val_scores.jsonl
  .venv/bin/python scripts/criteria_swap.py report   -> results/criteria_swap/
"""
import json, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "data/release/rows/benchmark"
OUT = ROOT / "results/criteria_swap"
OLD = ROOT / ("runs/Qwen3.5-4B__review-criteria__record-title+abstract__label-abstract_else_final__train-neg1/"
              "criteria_test/step-844/swap.json")
RUNS = {"0.8B s1": "0.8B_cochrane_lr0.0001_dta_cont_seed1", "0.8B s2": "0.8B_cochrane_lr0.0001_dta_cont_seed2",
        "0.8B s3": "0.8B_cochrane_lr0.0001_dta_cont_seed3", "4B": "4B_cochrane_lr0.0001_dta_cont_seed1",
        "9B": "9B_cochrane_lr0.0001_dta_cont_seed1"}
VARIANTS = {"own": "vllm", "swap": "vllm_swap", "nocrit": "vllm_nocrit"}


def build():
    OUT.mkdir(parents=True, exist_ok=True)
    swap = json.loads(OLD.read_text()) if not (OUT / "swap.json").exists() else json.loads((OUT / "swap.json").read_text())
    (OUT / "swap.json").write_text(json.dumps(swap, indent=1) + "\n")
    of = swap["criteria_of"]
    rows = [json.loads(l) for l in open(SRC / "val.jsonl")]
    crit = {}
    for r in rows:
        assert set(r["state"]["review"]) == {"criteria"}
        crit.setdefault(r["id"].split("|")[0], r["state"]["review"]["criteria"])
    assert set(of) == set(crit) == set(of.values()) and all(k != v for k, v in of.items()), "derangement of the val reviews"
    for name, f in [("release_swap", lambda rid: crit[of[rid]]), ("release_nocrit", lambda rid: "")]:
        out = ROOT / "data" / name / "rows/benchmark"
        out.mkdir(parents=True, exist_ok=True)
        with open(out / "val.jsonl", "w") as fo:
            for r in rows:
                c = f(r["id"].split("|")[0])
                fo.write(json.dumps({**r, "state": {**r["state"], "review": {"criteria": c}}}, ensure_ascii=False) + "\n")
        (out / "val.meta.jsonl").write_text((SRC / "val.meta.jsonl").read_text())
        print(name, len(rows), "rows,", len(crit), "reviews")


def report():
    import numpy as np
    import pandas as pd
    sys.path.insert(0, str(ROOT / "release"))
    from screener.metrics import holm, per_review, randomization_p
    L = ["# Criteria swap, frozen PicoJev models, 17 val reviews", ""]
    sc = {(m, v): pd.read_json(ROOT / "runs/final" / run / d / "val_scores.jsonl", lines=True)
          for m, run in RUNS.items() for v, d in VARIANTS.items()}
    base = sc["9B", "own"]
    for k, s in sc.items():
        assert len(s) == 27870 and (s.record_id.values == base.record_id.values).all(), k
    # random order: mean over 200 shuffles of the scores within a review
    rng = np.random.default_rng(0)
    rnd = pd.concat([per_review(base.assign(p=rng.random(len(base)))) for _ in range(200)])
    rnd = rnd.groupby(["level", "review_id", "metric"]).value.mean().reset_index().assign(system="random order", variant="own")
    pr = pd.concat([per_review(s).assign(model=m, variant=v) for (m, v), s in sc.items()])
    pr["system"] = pr.model.str.replace(r" s\d$", "", regex=True)
    pr = pr.groupby(["system", "variant", "level", "review_id", "metric"]).value.mean().reset_index()  # 0.8B: 3 seeds
    pr.to_csv(OUT / "per_review.csv", index=False)
    tab = pd.concat([pr, rnd]).pivot_table(index=["level", "system", "variant"], columns="metric", values="value")
    tab = tab[["MAP", "R@10%", "WSS@95%", "TNR@95%"]].round(1)
    tab.to_csv(OUT / "summary.csv")
    L += ["Macro over reviews, % (0.8B: mean of 3 seeds; random order: mean of 200 shuffles):", "",
          tab.reset_index().to_markdown(index=False), ""]
    tests = []
    for level in ("abstract", "final"):
        for system in ("0.8B", "4B", "9B"):
            for v in ("swap", "nocrit"):
                for metric in ("MAP", "WSS@95%"):
                    g = pr[(pr.level == level) & (pr.system == system) & (pr.metric == metric)]
                    d = (g[g.variant == v].set_index("review_id").value - g[g.variant == "own"].set_index("review_id").value).values
                    lo, hi = np.percentile(np.random.default_rng(0).choice(d, (10_000, len(d))).mean(1), [2.5, 97.5])
                    tests.append(dict(level=level, system=system, variant=v, metric=metric, n=len(d), diff=d.mean(),
                                      ci_low=lo, ci_high=hi, worse=int((d < 0).sum()), p=randomization_p(d)))
    tests = pd.DataFrame(tests)
    tests["p_holm"] = tests.groupby("level").p.transform(holm)  # 12 tests per label level
    tests.to_csv(OUT / "tests.csv", index=False)
    L += ["Changed criteria minus own criteria, per review (95% bootstrap CI, two-sided randomization test, Holm over "
          "the 12 tests of a label level):", "", tests.round(4).to_markdown(index=False, floatfmt=".3g"), ""]
    # how the scores change
    rows = []
    for m in RUNS:
        own = sc[m, "own"]
        for v in ("own", "swap", "nocrit"):
            s = sc[m, v]
            rho = [g.p.rank().corr(own.loc[g.index, "p"].rank()) for _, g in s.groupby("review_id")]
            rows.append(dict(model=m, variant=v, mean_p=s.p.mean(), share_above_05=100 * (s.p >= 0.5).mean(),
                             mean_p_includes=s.p[s.label_abstract == 1].mean(), spearman_with_own=np.mean(rho),
                             spearman_min=np.min(rho), spearman_max=np.max(rho)))
    sp = pd.DataFrame(rows)
    sp.to_csv(OUT / "scores.csv", index=False)
    L += ["Scores (records pooled; Spearman with the own-criteria scores within a review, mean and range over reviews):",
          "", sp.round(3).to_markdown(index=False), ""]
    print("\n".join(L))
    (OUT / "report.md").write_text("\n".join(L) + "\n")


if __name__ == "__main__":
    {"build": build, "report": report}[sys.argv[1]]()
