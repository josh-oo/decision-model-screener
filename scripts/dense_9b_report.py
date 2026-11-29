"""9B robustness row for the search without a Boolean query (FINDINGS entry 43; pre-declared in paper/NOTES.md
2026-11-29): final 9B on the top 100k Llama-HyDE MedCPT candidates of the 20 test reviews (runs/dense-9b-100k.sh).
K = 50,000 (frozen) is read off the same scores as the top 50k by dense rank; K = 100,000 is the robustness row.

  .venv/bin/python scripts/dense_9b_report.py

Threshold: the 9B has no val scores on dense candidates, so its cut is the highest P with pooled abstract-level
sensitivity >= 95% on its val Boolean-set scores (all 17 val reviews), applied once to test. For comparison the 0.8B
(seeds 1-3) gets the same kind of cut (fitted on its val Boolean-set scores) next to its dense-fitted cut of entry 43.
Labels: CLEF qrels (Boolean set only; unjudged records counted as irrelevant). Reads for 95%: model order, threshold-free.
Outputs: results/dense_search/9b_per_review.csv, 9b_report.md.
"""
import json, sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "scripts")]
import dense_search as ds  # noqa: E402

RUNS = ds.RUNS
TARGET = 0.95


def boolean_cut(run):
    """95% pooled abstract-level cut from the run's val scores on the Boolean set."""
    rv = ds.reviews("val")
    v = pd.read_json(RUNS / run / "vllm" / "val_scores.jsonl", lines=True)
    v["pmid"] = v.record_id.str.removeprefix("pmid:")
    pos = []
    for rid, r in rv.items():
        got = dict(zip(v[v.review_id == rid].pmid, v[v.review_id == rid].p))
        pos += [got.get(p, -np.inf) for p in r["abs"]]
    return ds.fit_threshold(pos, TARGET)


def evaluate(model, run, frames, boolean, cuts, rvs):
    rows = []
    for rid, d in frames.items():
        r, b = rvs[rid], boolean[rid]
        n_abs, n_con = len(r["abs"]), len(r["content"])
        od = d.sort_values("p", ascending=False)
        yd = od.pmid.isin(r["abs"]).to_numpy()
        yj = od[od.in_boolean].pmid.isin(r["abs"]).to_numpy()
        yb = b.sort_values("p", ascending=False).pmid.isin(r["abs"]).to_numpy()
        row = {"model": model, "run": run, "review": rid, "includes_abs": n_abs, "includes_content": n_con,
               "retrieved_abs": d.pmid.isin(r["abs"]).sum() / n_abs,
               "retrieved_content": d.pmid.isin(r["content"]).sum() / n_con if n_con else np.nan,
               "reads95_dense": ds.reads_for(yd, n_abs, 0.95), "reads95_dense_judged": ds.reads_for(yj, n_abs, 0.95),
               "reads95_boolean": ds.reads_for(yb, n_abs, 0.95)}
        for name, (t_dense, t_bool) in cuts.items():
            kept, kb = d[d.p >= t_dense], b[b.p >= t_bool]
            row |= {f"{name}_t": t_dense, f"{name}_kept": len(kept), f"{name}_kept_unjudged": int((~kept.in_boolean).sum()),
                    f"{name}_sens_abs": kept.pmid.isin(r["abs"]).sum() / n_abs,
                    f"{name}_sens_content": kept.pmid.isin(r["content"]).sum() / n_con if n_con else np.nan,
                    f"{name}_bool_kept": len(kb), f"{name}_bool_sens_abs": kb.pmid.isin(r["abs"]).sum() / n_abs,
                    f"{name}_bool_sens_content": kb.pmid.isin(r["content"]).sum() / n_con if n_con else np.nan}
        rows.append(row)
    return rows


def main():
    rvs = ds.reviews("test")
    per = pd.read_csv(ds.OUT / "per_review.csv")
    per = per[(per.target == TARGET) & (per.split == "test")]
    rows = []
    # 9B: scores on the top 100k; K = 50k = the first 50k by dense rank (meta of the 100k rows)
    run9 = "9B_cochrane_lr0.0001_dta_seed1"
    t9 = boolean_cut(run9)
    b9 = pd.read_json(RUNS / run9 / "vllm" / "test_scores.jsonl", lines=True)
    b9["pmid"] = b9.record_id.str.removeprefix("pmid:")
    bool9 = {rid: b9[b9.review_id == rid] for rid in rvs}
    for k in (50_000, 100_000):
        frames = {}
        for rid in rvs:
            d = pd.read_json(RUNS / run9 / "vllm_dense100k" / f"dense_test_{rid}_scores.jsonl", lines=True)
            d["pmid"] = d.record_id.str.removeprefix("pmid:")
            frames[rid] = d[d.dense_rank <= k]
        rows += [x | {"K": k} for x in evaluate("9B", run9, frames, bool9, {"boolcut": (t9, t9)}, rvs)]
    # 0.8B, 3 seeds, K = 50k: Boolean-fitted cut (as the 9B) and the dense-fitted cut of entry 43
    for seed in (1, 2, 3):
        run = f"0.8B_cochrane_lr0.0001_dta_seed{seed}"
        t8 = boolean_cut(run)
        b8 = pd.read_json(RUNS / run / "vllm" / "test_scores.jsonl", lines=True)
        b8["pmid"] = b8.record_id.str.removeprefix("pmid:")
        frames = {}
        for rid in rvs:
            d = pd.read_json(RUNS / run / "vllm_dense" / f"dense_test_{rid}_scores.jsonl", lines=True)
            d["pmid"] = d.record_id.str.removeprefix("pmid:")
            frames[rid] = d
        t_dense = per[per.seed == seed].set_index("review")
        out = evaluate("0.8B", run, frames, {rid: b8[b8.review_id == rid] for rid in rvs}, {"boolcut": (t8, t8)}, rvs)
        for x in out:  # entry 43's cut: dense-fitted for dense, Boolean-LORO-fitted for the Boolean set
            x |= {"K": 50_000, "densecut_kept": t_dense.kept_dense[x["review"]],
                  "densecut_sens_abs": t_dense.sens_abs_dense[x["review"]],
                  "densecut_sens_content": t_dense.sens_content_dense[x["review"]]}
        rows += out
    df = pd.DataFrame(rows)
    df.to_csv(ds.OUT / "9b_per_review.csv", index=False)

    def macro(g):  # 0.8B: macro over reviews per seed, then mean over seeds; 9B: one seed
        m = g.groupby("run").mean(numeric_only=True).mean()
        reach = g.dropna(subset=["reads95_dense"])
        med = reach.groupby("run")[["reads95_dense", "reads95_dense_judged", "reads95_boolean"]].median().mean()
        return m, med, reach.review.nunique()

    lines = ["# 9B robustness row: search without a Boolean query, test (20 reviews)", "",
             "Macro over the 20 test reviews (0.8B: mean of 3 seeds). CLEF qrels, unjudged = irrelevant. Cut: 95% pooled "
             "abstract-level sensitivity on the model's val Boolean-set scores ('Boolean-fitted'); entry 43's dense-fitted "
             "cut for the 0.8B in brackets. Reads for 95%: median over reviews where the candidates hold >= 95% of the "
             "abstract-level includes.", "",
             "| | 0.8B, 50k | 9B, 50k | 9B, 100k |", "|---|---|---|---|"]
    cells = {}
    for key, sel in (("08", (df.model == "0.8B")), ("9_50", (df.model == "9B") & (df.K == 50_000)),
                     ("9_100", (df.model == "9B") & (df.K == 100_000))):
        cells[key] = macro(df[sel])
    (m8, d8, n8), (m50, d50, n50), (m100, d100, n100) = cells["08"], cells["9_50"], cells["9_100"]
    f = lambda m, a, b: f"{100 * m[a]:.1f} / {100 * m[b]:.1f}"
    lines += [
        f"| Includes retrieved, abs / content | {f(m8, 'retrieved_abs', 'retrieved_content')} | "
        f"{f(m50, 'retrieved_abs', 'retrieved_content')} | {f(m100, 'retrieved_abs', 'retrieved_content')} |",
        f"| Sensitivity, abs / content (Boolean-fitted cut) | {f(m8, 'boolcut_sens_abs', 'boolcut_sens_content')} "
        f"[{f(m8, 'densecut_sens_abs', 'densecut_sens_content')}] | {f(m50, 'boolcut_sens_abs', 'boolcut_sens_content')} | "
        f"{f(m100, 'boolcut_sens_abs', 'boolcut_sens_content')} |",
        f"| Records kept per review (unjudged) | {m8.boolcut_kept:,.0f} ({m8.boolcut_kept_unjudged:,.0f}) "
        f"[{m8.densecut_kept:,.0f}] | {m50.boolcut_kept:,.0f} ({m50.boolcut_kept_unjudged:,.0f}) | "
        f"{m100.boolcut_kept:,.0f} ({m100.boolcut_kept_unjudged:,.0f}) |",
        f"| Same model on the Boolean set: sensitivity abs / content, kept | "
        f"{f(m8, 'boolcut_bool_sens_abs', 'boolcut_bool_sens_content')}, {m8.boolcut_bool_kept:,.0f} | "
        f"{f(m50, 'boolcut_bool_sens_abs', 'boolcut_bool_sens_content')}, {m50.boolcut_bool_kept:,.0f} | same |",
        f"| Reads for 95% abs, median (judged only) [Boolean set] | {d8.reads95_dense:,.0f} ({d8.reads95_dense_judged:,.0f}) "
        f"[{d8.reads95_boolean:,.0f}], {n8} reviews | {d50.reads95_dense:,.0f} ({d50.reads95_dense_judged:,.0f}) "
        f"[{d50.reads95_boolean:,.0f}], {n50} | {d100.reads95_dense:,.0f} ({d100.reads95_dense_judged:,.0f}) "
        f"[{d100.reads95_boolean:,.0f}], {n100} |", "",
        f"Cuts: 9B {t9:.4f}; 0.8B Boolean-fitted {', '.join(f'{x:.4f}' for x in df[df.model == '0.8B'].groupby('run').boolcut_t.first())}."]
    (ds.OUT / "9b_report.md").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
