"""Frozen cutoff for the dense MedCPT search (FINDINGS entry 30), fitted on all 17 val reviews, to apply once on test.

For each query (hyde-llama, hyde-opus, title) and target macro abstract-level recall, the cheapest setting of each rule
that reaches the target pooled over the 17 val reviews (in-sample; the leave-one-review-out estimate of the same rule
is in results/expansion_dense/stopping.jsonl, `expansion_dense.py stop`):
  K   = read the top K of the ranking
  abs = read every record with MedCPT score >= t
Also macro recall at fixed K for each query, and the reviews below 100% there. Recall against the CLEF val qrels
(Boolean candidate set only); every include counts, also CD006715's one outside the date range. Lists cut at 1M.

  .venv/bin/python scripts/dense_cutoff.py   -> results/expansion_dense/cutoffs.json + stdout
"""
import json, sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "src"), str(ROOT / "scripts")]
import expansion_val as ev  # noqa: E402

RUNOUT = ROOT / "runs" / "expansion_dense"
OUT = ROOT / "results" / "expansion_dense" / "cutoffs.json"
QUERIES = ["hyde-llama", "hyde-opus", "title"]
TARGETS = [0.90, 0.95, 0.98, 0.99]
K_SHOW = [5_000, 10_000, 20_000, 30_000, 50_000, 100_000, 200_000, 1_000_000]
NEVER = 10 ** 9

rv = ev.reviews()
rids = list(rv)
result = {}
for q in QUERIES:
    data = {}
    for rid in rids:
        z = np.load(RUNOUT / f"{q}__{rid}.npz")
        pos = {str(p): i for i, p in enumerate(z["pmid"])}
        data[rid] = {"score": z["score"].astype(np.float64),
                     **{lvl: np.array([pos.get(p, NEVER) for p in rv[rid][lvl]]) for lvl in ("abs", "content")}}

    def recall(ns, lvl="abs"):  # per-review recall when reading the first ns[r] records
        return {r: float((data[r][lvl] < ns[r]).mean()) for r in rids if len(data[r][lvl])}

    def macro(ns, lvl="abs"):
        return float(np.mean(list(recall(ns, lvl).values())))

    res = {"fixed_K": {}, "fitted": {}}
    for k in K_SHOW:
        ns = {r: min(k, len(data[r]["score"])) for r in rids}
        per = recall(ns)
        res["fixed_K"][k] = {"recall_abs": macro(ns), "recall_content": macro(ns, "content"),
                             "below_100": {r: round(x, 3) for r, x in per.items() if x < 1}}
    # every include's rank is a candidate K; every include's score a candidate threshold
    ranks = np.unique(np.concatenate([data[r]["abs"][data[r]["abs"] < NEVER] + 1 for r in rids]))
    thr = np.unique(np.concatenate([data[r]["score"][data[r]["abs"][data[r]["abs"] < NEVER]] for r in rids]))[::-1]
    for target in TARGETS:
        fit = {}
        for k in ranks:  # ascending: first that reaches the target is the cheapest
            ns = {r: min(int(k), len(data[r]["score"])) for r in rids}
            if macro(ns) >= target:
                fit["K"] = {"K": int(k), "n_mean": float(np.mean(list(ns.values()))), "recall_abs": macro(ns),
                            "recall_content": macro(ns, "content")}
                break
        for t in thr:  # descending threshold = ascending budget
            ns = {r: int(np.searchsorted(-data[r]["score"], -t, side="right")) for r in rids}
            if macro(ns) >= target:
                n = list(ns.values())
                fit["abs"] = {"t": float(t), "n_mean": float(np.mean(n)), "n_min": min(n), "n_max": max(n),
                              "recall_abs": macro(ns), "recall_content": macro(ns, "content")}
                break
        res["fitted"][target] = fit
    result[q] = res

OUT.write_text(json.dumps(result, indent=1))
loro = {(r["query"], r["target"], r["rule"]): r for r in map(json.loads, open(OUT.parent / "stopping.jsonl"))}
for q, res in result.items():
    print(f"\n== {q}\nfixed K: macro recall abs / content, reviews below 100% abs")
    for k, v in res["fixed_K"].items():
        print(f"  K={k:>9,}  {100 * v['recall_abs']:5.1f} / {100 * v['recall_content']:5.1f}  {v['below_100']}")
    print("fitted on all 17 (in-sample) | LORO estimate of the same rule (stopping.jsonl)")
    for target, fit in res["fitted"].items():
        for rule, f in fit.items():
            par = f"K={f['K']:,}" if rule == "K" else f"t={f['t']:.3f} (n {f['n_min']:,}-{f['n_max']:,})"
            lo = loro.get((q, target, rule))
            lo_s = f"LORO {100 * lo['macro_recall']:.1f}, n mean {lo['n_mean']:,.0f}" if lo else ""
            print(f"  target {target:.0%} {rule:3} {par:32} n mean {f['n_mean']:>9,.0f}  "
                  f"recall {100 * f['recall_abs']:.1f} / {100 * f['recall_content']:.1f}  | {lo_s}")
