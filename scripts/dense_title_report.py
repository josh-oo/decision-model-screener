"""Section 6 with the review title as the query of the dense search and one threshold per model (user 2026-12-16,
FINDINGS 87): every number of the section's text, Table tab:subtask1 and Figure fig:search-venn.

Pipeline: first 50,000 records per review of MedCPT with the review title (Query Encoder; FINDINGS 84), ranked by the
frozen 0.8B (seeds 1-3) and 9B (score files of runs/dense-title.sh, FINDINGS 85; nothing is scored here).
Threshold: the model's threshold of the standard setting, i.e. the highest score at which the 17 val reviews keep on
average 95% of their abstract-level includes (scripts/threshold_rule.py on the Boolean val scores). The search does not
enter it (before: val includes outside the pool counted as missed, which made the threshold depend on the pool).
Labels: CLEF TAR 2019 Subtask 1 test labels (abs, content), all includes of a review; inside the Boolean search they
equal the Task 2 includes. 0.8B: per seed, then mean of the 3 seeds.
Tests: differences per review, 95% bootstrap CI over reviews, paired randomization test, Holm per family.

  .venv/bin/python scripts/dense_title_report.py
    -> results/dense_search/title_final.md, title_final_regions.csv, title_final_per_review.csv, title_final_tests.csv
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "release")]
from screener.metrics import holm, randomization_p  # noqa: E402
from threshold_rule import macro_threshold_df  # noqa: E402

R = ROOT / "runs" / "final"
OUT = ROOT / "results" / "dense_search"
K = 50_000
RUNS = {1: "0.8B_cochrane_lr0.0001_dta_cont_seed1", 2: "0.8B_cochrane_lr0.0001_dta_cont_seed2",
        3: "0.8B_cochrane_lr0.0001_dta_cont_seed3", 9: "9B_cochrane_lr0.0001_dta_cont_seed1"}
MODELS = (("0.8B", (1, 2, 3)), ("9B", (9,)))
T1 = ROOT / "data/raw/clef_tar_2019_task1_official"
L = ["# Section 6 with the title query and one threshold per model (20 intervention test reviews, K = 50,000)", ""]


def say(*lines):
    for line in lines:
        print(line)
        L.append(line)


def test(dd):
    dd = np.asarray(dd, dtype=float)
    lo, hi = np.percentile(np.random.default_rng(0).choice(dd, (10_000, len(dd))).mean(1), [2.5, 97.5])
    return dict(n=len(dd), diff=dd.mean(), ci_low=lo, ci_high=hi, better=int((dd > 0).sum()), worse=int((dd < 0).sum()),
                p=randomization_p(dd))


thr = {}
for k, run in RUNS.items():
    v = pd.read_json(R / run / "vllm/val_scores.jsonl", lines=True)
    thr[k] = macro_threshold_df(v[v.label_abstract == 1])
say("Thresholds (val Boolean scores, macro rule): 0.8B " + " / ".join(f"{thr[s]:.4f}" for s in (1, 2, 3))
    + f", 9B {thr[9]:.4f}", "")

revs = sorted(p.name.split("_")[2] for p in (R / RUNS[9] / "vllm_dense_title").glob("dense_test_*_scores.jsonl"))
assert len(revs) == 20
S1 = {n: {(l.split()[0], "pmid:" + l.split()[2]) for l in open(T1 / f"task1.test.{n}.intervention.2019.qrels")
          if l.split()[3] == "1" and l.split()[0] in revs} for n in ("abs", "content")}
b0 = pd.read_json(R / RUNS[1] / "vllm/test_scores.jsonl", lines=True)
b0 = b0[b0.review_id.isin(revs)]
B = set(zip(b0.review_id, b0.record_id))
INC = {k for k, l in zip(zip(b0.review_id, b0.record_id), b0.label_abstract) if l == 1}
INCC = {k for k, l in zip(zip(b0.review_id, b0.record_id), b0.label_final) if l == 1}
assert INC == S1["abs"] & B
nB = b0.groupby("review_id").size().reindex(revs)
data = {k: pd.concat([pd.read_json(R / run / "vllm_dense_title" / f"dense_test_{r}_scores.jsonl", lines=True) for r in revs])
        for k, run in RUNS.items()}
assert all(len(d) == 20 * K for d in data.values())
D = set(zip(data[9].review_id, data[9].record_id))
M = {k: set(zip(d[d.p >= thr[k]].review_id, d[d.p >= thr[k]].record_id)) for k, d in data.items()}

say("## Searches", "",
    f"- Boolean searches: {len(B):,} records, {len(INC)} abstract-level and {len(INCC)} content-level includes.",
    f"- Dense search retrieves {len(B & D):,} of them ({100 * len(B & D) / len(B):.0f}%), with {len(INC & D)} of the "
    f"{len(INC)} abstract-level includes ({100 * len(INC & D) / len(INC):.1f}%) and {len(INCC & D)} of the {len(INCC)} "
    f"content-level includes ({100 * len(INCC & D) / len(INCC):.1f}%).",
    f"- Candidates outside the Boolean searches: {len(D - B):,}; Subtask 1 includes among them: abstract level "
    f"{len(S1['abs'] & (D - B))}, content level {len(S1['content'] & (D - B))}.",
    f"- Subtask 1 includes: abstract level {len(S1['abs']):,} ({len(S1['abs'] & D):,} among the candidates, "
    f"{len(S1['abs'] - B - D)} in neither search), content level {len(S1['content'])} ({len(S1['content'] & D)}, "
    f"{len(S1['content'] - B - D)}).", "")

reg = []
for s in (1, 2, 3):
    m8, m9 = M[s], M[9]
    regions = {"B only": B - D}
    for base, bn in ((D & B, "B&D"), (D - B, "D only")):
        regions[f"{bn}, no model"] = base - m8 - m9
        regions[f"{bn}, 0.8B only"] = (base & m8) - m9
        regions[f"{bn}, 9B only"] = (base & m9) - m8
        regions[f"{bn}, 0.8B and 9B"] = base & m8 & m9
    reg += [dict(seed=s, region=n, records=len(v), s1_abs=len(v & S1["abs"]), s1_content=len(v & S1["content"]))
            for n, v in regions.items()]
reg = pd.DataFrame(reg)
reg.to_csv(OUT / "title_final_regions.csv", index=False)
say("## Venn regions (totals over the 20 reviews; 0.8B mean over seeds)", "",
    reg.groupby("region", sort=False)[["records", "s1_abs", "s1_content"]].mean().round(1).to_markdown(), "")

rows = []
for name, keys in MODELS:
    for k in keys:
        for r in revs:
            sel = {x for x in M[k] if x[0] == r}
            row = dict(model=name, seed=k if name == "0.8B" else 1, review=r, boolean_records=int(nB[r]), selected=len(sel),
                       selected_in_boolean=len(sel & B))
            for n in ("abs", "content"):
                gold = {x for x in S1[n] if x[0] == r}
                row |= {f"includes_{n}": len(gold), f"selected_{n}": len(sel & gold),
                        f"sens_{n}": 100 * len(sel & gold) / len(gold) if gold else np.nan}
            gb = {x for x in INC if x[0] == r}
            row["sens_boolean_abs"] = 100 * len(sel & gb) / len(gb)
            rows.append(row)
pr = pd.DataFrame(rows)
pr.to_csv(OUT / "title_final_per_review.csv", index=False)
say("## Selection at the threshold", "", "| | 0.8B | 9B |", "|---|---|---|")
tot = pr.groupby(["model", "seed"]).sum(numeric_only=True).groupby("model").mean()
mac = pr.groupby(["model", "seed"]).mean(numeric_only=True).groupby("model").mean()
more = pr.groupby(["model", "review"])[["selected", "boolean_records"]].mean()
for lab, f in (
        ("Records selected", lambda m: f"{tot.loc[m, 'selected']:,.0f}"),
        ("per review", lambda m: f"{tot.loc[m, 'selected'] / 20:,.0f}"),
        ("fewer than the Boolean searches, %", lambda m: f"{100 * (1 - tot.loc[m, 'selected'] / len(B)):.1f}"),
        ("reviews with more selected records than Boolean records", lambda m: f"{(more.loc[m].selected > more.loc[m].boolean_records).sum()} / 20"),
        ("Abstract-level includes selected", lambda m: f"{tot.loc[m, 'selected_abs']:,.1f}"),
        ("more than the Boolean searches (937), %", lambda m: f"{100 * (tot.loc[m, 'selected_abs'] / len(INC) - 1):.1f}"),
        ("Sensitivity, Subtask 1 abstract level (macro)", lambda m: f"{mac.loc[m, 'sens_abs']:.1f}"),
        ("Sensitivity, Subtask 1 content level (macro, 18 reviews)", lambda m: f"{mac.loc[m, 'sens_content']:.1f}"),
        ("Sensitivity, includes of the Boolean search (macro)", lambda m: f"{mac.loc[m, 'sens_boolean_abs']:.1f}")):
    say(f"| {lab} | {f('0.8B')} | {f('9B')} |")
say("")

# Table tab:subtask1: baselines against the dense search (MedCPT, title), abstract level
bp = pd.read_csv(OUT / "bm25_pubmed_per_review.csv")
bp = bp[bp["labels"] == "CLEF abs"].set_index(["system", "review"])
ME = ["R@100", "R@1000", "R@5000", "R@50000", "AP"]
tests = []
for other in ("BM25 (title)", "BM25 (hyde)", "Dense search (MedCPT, HyDE)"):
    for m in ME:
        dd = 100 * (bp.loc[other][m] - bp.loc["MedCPT (title)"][m].reindex(bp.loc[other].index))
        tests.append(dict(family=f"{other} - dense search (title)", a=other, metric=m, **test(dd.values)))  # Holm over its 5
tp = pd.read_csv(OUT / "title_pool_per_review.csv")
tp = tp[(tp.pool == "title") & (tp["labels"] == "abs")].set_index(["m", "review"])
for mo in ("0.8B", "9B"):
    for m in ("R@100", "R@1000", "R@5000", "AP"):
        dd = tp.loc[mo][m] - tp.loc["MedCPT"][m].reindex(tp.loc[mo].index)
        tests.append(dict(family="PicoJev - dense search (title)", a=mo, metric=m, **test(dd.values)))
tests = pd.DataFrame(tests)
tests["p_holm"] = tests.groupby("family").p.transform(lambda p: holm(p))
tests.to_csv(OUT / "title_final_tests.csv", index=False)
say("## Rankings against the order of the dense search (MedCPT, title), abstract level, points", "",
    "Macro values: " + "; ".join(f"{s} " + " / ".join(f"{100 * bp.loc[s][m].mean():.1f}" for m in ME) for s in
                                  ("BM25 (title)", "BM25 (hyde)", "Dense search (MedCPT, HyDE)", "MedCPT (title)"))
    + " (R@100 / R@1k / R@5k / R@50k / MAP); PicoJev on the title pool: "
    + "; ".join(f"{mo} " + " / ".join(f"{tp.loc[mo][m].mean():.1f}" for m in ME) for mo in ("0.8B", "9B")), "",
    tests.round(4).to_markdown(index=False), "")

# the example of Figure fig:wording (CD007867, PMID 22307571)
ex = []
for k, d in data.items():
    d = d[d.review_id == "CD007867"].copy()
    d["rank"] = d.p.rank(ascending=False, method="first")
    x = d[d.record_id == "pmid:22307571"].iloc[0]
    ex.append(f"{'9B' if k == 9 else f'0.8B s{k}'}: rank {int(x['rank'])}, p {x.p:.3f}")
say(f"Example record PMID 22307571 (CD007867): rank {int(x.dense_rank)} of the dense search; " + "; ".join(ex))
(OUT / "title_final.md").write_text("\n".join(L) + "\n")
