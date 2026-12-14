"""Search without a Boolean query with the continued-adapter models (recipe 2026-11-29): every number of the paper's
section "Screening without a Boolean query" (Table tab:search, Figure fig:search-venn, text) for
0.8B_cochrane_lr0.0001_dta_cont_seed{1,2,3} and 9B_cochrane_lr0.0001_dta_cont_seed1, K = 50,000, 20 test reviews.
From the frozen score files only (runs/dense-cont.sh, runs/dense-9b-cont.sh; scorer unchanged). Run first:

  DENSE_SET=cont .venv/bin/python scripts/dense_search.py report     # 0.8B, -> per_review_cont.csv
  .venv/bin/python scripts/dense_cont_report.py

Definitions as for the old models (FINDINGS 43; dense_threshold_rule.py, dense_boolean_venn.py, dense_search_regions.py):
- Thresholds (macro rule of paper/NOTES.md 2026-12-09, scripts/threshold_rule.py): dense = the highest score at which
  the 17 val reviews keep on average 95% of their abstract-level includes, includes outside the top K counting as missed. 0.8B: from its val dense scores (per_review_cont.csv,
  t_dense); 9B: from its val Boolean-set scores of the includes inside the top K (no val dense scoring; a record's
  score does not depend on the search, checked here on the 0.8B). Boolean = the same on the val Boolean-set scores.
- Labels: CLEF TAR qrels, abstract and content level, Boolean set only; unjudged = not relevant. Regions also
  count the Subtask 1 test labels (s1_abs, s1_content; all includes, also outside the Boolean search; FINDINGS 68). Listed = on the
  review's Cochrane reference lists (results/dense_search/unjudged_cochrane.csv, model-independent matching).
- 0.8B: per seed, then mean over seeds. Overlap = records read with both searches / records read with the Boolean
  search, pooled over the 20 reviews.
Outputs: results/dense_search/{cont_per_review.csv, cont_regions.csv, cont_report.md}
"""
import json, math, sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "scripts")]
import dense_search as ds  # noqa: E402

R = ROOT / "runs" / "final"
OUT = ROOT / "results" / "dense_search"
K, TARGET = 50_000, 0.95
RUN8 = "0.8B_cochrane_lr0.0001_dta_cont_seed{}"
RUN9 = "9B_cochrane_lr0.0001_dta_cont_seed1"


from threshold_rule import macro_threshold  # noqa: E402


def top_pmids(rid):
    z = np.load(ROOT / f"runs/expansion_dense/hyde-llama__{rid}.npz")
    return {f"pmid:{p}" for p in z["pmid"][:K]}


def val_cuts(run, top):
    v = pd.read_json(R / run / "vllm/val_scores.jsonl", lines=True)
    inc = v[v.label_abstract == 1]
    found = [[p if x in top[r] else -np.inf for x, p in zip(g.record_id, g.p)] for r, g in inc.groupby("review_id")]
    return (macro_threshold(found, TARGET),
            macro_threshold([g.p.values for _, g in inc.groupby("review_id")], TARGET))  # (dense rule, Boolean)


per8 = pd.read_csv(OUT / "per_review_cont.csv")
per8 = per8[(per8.target == TARGET) & (per8.split == "test")]
revs = sorted(per8.review.unique())
val_ids = sorted(ds.reviews("val"))
top = {rid: top_pmids(rid) for rid in val_ids}
cuts = {}
for s in (1, 2, 3):
    cuts[s] = val_cuts(RUN8.format(s), top)
    t_dense = per8[per8.seed == s].t_dense.iloc[0]
    print(f"0.8B seed {s}: rule on Boolean val scores {cuts[s][0]:.4f}, fitted on val dense scores {t_dense:.4f}, "
          f"Boolean {cuts[s][1]:.4f}")
    cuts[s] = (t_dense, cuts[s][1])
cuts[9] = val_cuts(RUN9, top)
print(f"9B: dense rule {cuts[9][0]:.4f}, Boolean {cuts[9][1]:.4f}")

u = pd.read_csv(OUT / "unjudged_cochrane.csv", dtype={"pmid": str})
u = u[u.split == "test"]
LISTED = {(r, "pmid:" + p) for r, p in zip(u.review, u.pmid)}
LISTED_INC = {(r, "pmid:" + p) for r, p, g in zip(u.review, u.pmid, u.group) if g == "included"}
# CLEF TAR 2019 Subtask 1 test labels (positives only; all includes, inside the Boolean search or not; FINDINGS 68)
T1 = ROOT / "data/raw/clef_tar_2019_task1_official"
S1 = {n: {(t, "pmid:" + x) for t, x in (l.split()[0:3:2] for l in open(T1 / f"task1.test.{n}.intervention.2019.qrels"))}
      for n in ("abs", "content")}

rows, sets = [], {}
for key, run in [(s, RUN8.format(s)) for s in (1, 2, 3)] + [(9, RUN9)]:
    td, tb = cuts[key]
    ball = pd.read_json(R / run / "vllm/test_scores.jsonl", lines=True)
    D, RD, RB = set(), set(), set()
    for rid in revs:
        b = ball[ball.review_id == rid]
        d = pd.read_json(R / run / "vllm_dense" / f"dense_test_{rid}_scores.jsonl", lines=True)
        assert len(d) == K and d.dense_rank.max() == K
        n_abs, n_con = int((b.label_abstract == 1).sum()), int((b.label_final == 1).sum())
        kd, kb = d[d.p >= td], b[b.p >= tb]
        od = d.sort_values("p", ascending=False)
        yd = (od.label_abstract == 1).to_numpy()
        yj = (od[od.in_boolean].label_abstract == 1).to_numpy()
        yb = (b.sort_values("p", ascending=False).label_abstract == 1).to_numpy()
        rb, rd = set(kb.record_id), set(kd.record_id)
        D |= {(rid, x) for x in d.record_id}
        RD |= {(rid, x) for x in rd}
        RB |= {(rid, x) for x in rb}
        rows.append(dict(
            model="9B" if key == 9 else "0.8B", seed=1 if key == 9 else key, review=rid, t_dense=td, t_boolean=tb,
            boolean_records=len(b), includes_abs=n_abs, includes_content=n_con,
            retrieved_abs=(d.label_abstract == 1).sum() / n_abs,
            retrieved_content=(d.label_final == 1).sum() / n_con if n_con else np.nan,
            kept_dense=len(kd), kept_dense_boolean=int(kd.in_boolean.sum()), kept_dense_unjudged=int((~kd.in_boolean).sum()),
            sens_abs_dense=(kd.label_abstract == 1).sum() / n_abs,
            sens_content_dense=(kd.label_final == 1).sum() / n_con if n_con else np.nan,
            kept_boolean=len(kb), sens_abs_boolean=(kb.label_abstract == 1).sum() / n_abs,
            sens_content_boolean=(kb.label_final == 1).sum() / n_con if n_con else np.nan,
            read_both=len(rb & rd), listed_kept=len({(rid, x) for x in rd} & LISTED),
            listed_included_kept=len({(rid, x) for x in rd} & LISTED_INC),
            reads95_dense=ds.reads_for(yd, n_abs, 0.95), reads95_dense_judged=ds.reads_for(yj, n_abs, 0.95),
            reads95_boolean=ds.reads_for(yb, n_abs, 0.95)))
    sets[key] = (D, RD, RB)
df = pd.DataFrame(rows)
df.to_csv(OUT / "cont_per_review.csv", index=False)

# check against dense_search.py report (0.8B)
m = df[df.model == "0.8B"].merge(per8, on=["seed", "review"], suffixes=("", "_ds"))
for c in ("kept_dense", "kept_dense_unjudged", "kept_boolean", "sens_abs_dense", "sens_abs_boolean", "reads95_dense"):
    assert np.allclose(m[c].astype(float), m[c + "_ds"].astype(float), equal_nan=True), c

# Venn regions (Figure): Boolean B, dense D, read behind the 0.8B (per seed) and the 9B, (review, record) pairs summed
b0 = pd.read_json(R / RUN8.format(1) / "vllm/test_scores.jsonl", lines=True)
b0 = b0[b0.review_id.isin(revs)]
B = set(zip(b0.review_id, b0.record_id))
INC = {k for k, l in zip(zip(b0.review_id, b0.record_id), b0.label_abstract) if l == 1}
D, M9 = sets[9][0], sets[9][1]
assert all(sets[s][0] == D for s in (1, 2, 3)) and LISTED <= D - B
reg = []
for s in (1, 2, 3):
    m8 = sets[s][1]
    regions = {"B only": B - D}
    for base, bname in ((D & B, "B&D"), (D - B, "D only")):
        regions[f"{bname}, no model"] = base - m8 - M9
        regions[f"{bname}, 0.8B only"] = (base & m8) - M9
        regions[f"{bname}, 9B only"] = (base & M9) - m8
        regions[f"{bname}, 0.8B and 9B"] = base & m8 & M9
    for k, v in regions.items():
        reg.append(dict(seed=s, region=k, records=len(v), includes=len(v & INC), listed=len(v & LISTED),
                        listed_included=len(v & LISTED_INC),
                        s1_abs=len(v & S1["abs"]), s1_content=len(v & S1["content"])))
reg = pd.DataFrame(reg)
reg.to_csv(OUT / "cont_regions.csv", index=False)
regm = reg.groupby("region", sort=False)[["records", "includes", "listed", "listed_included", "s1_abs", "s1_content"]].mean().round(0).astype(int)

# report
L = ["# Search without a Boolean query, continued-adapter models, 20 test reviews, K = 50,000", "",
     "Macro over reviews (0.8B: per seed, then mean of 3 seeds). CLEF qrels, unjudged = not relevant. Thresholds: val "
     "rule (macro: val reviews keep 95% of their abstract-level includes on average; dense: unretrieved = missed).", "",
     f"Thresholds: 0.8B dense {', '.join(f'{cuts[s][0]:.4f}' for s in (1, 2, 3))}, Boolean "
     f"{', '.join(f'{cuts[s][1]:.4f}' for s in (1, 2, 3))}; 9B dense {cuts[9][0]:.4f}, Boolean {cuts[9][1]:.4f}", "",
     "| | 0.8B Boolean | 0.8B dense | 9B Boolean | 9B dense |", "|---|---|---|---|---|"]
mac = {mo: df[df.model == mo].groupby("seed").mean(numeric_only=True).mean() for mo in ("0.8B", "9B")}
pct = lambda x: f"{100 * x:.1f}"
for label, cb, cd in (("Sensitivity abs", "sens_abs_boolean", "sens_abs_dense"),
                      ("Sensitivity content", "sens_content_boolean", "sens_content_dense"),
                      ("Records read", "kept_boolean", "kept_dense")):
    f = (lambda x: f"{x:,.0f}") if label == "Records read" else pct
    L.append(f"| {label} | {f(mac['0.8B'][cb])} | {f(mac['0.8B'][cd])} | {f(mac['9B'][cb])} | {f(mac['9B'][cd])} |")
L.append(f"| Read, in Boolean set / other | {mac['0.8B'].kept_boolean:,.0f} / -- | {mac['0.8B'].kept_dense_boolean:,.0f} / "
         f"{mac['0.8B'].kept_dense_unjudged:,.0f} | {mac['9B'].kept_boolean:,.0f} / -- | "
         f"{mac['9B'].kept_dense_boolean:,.0f} / {mac['9B'].kept_dense_unjudged:,.0f} |")
L.append(f"| Includes retrieved abs / content | | {pct(mac['0.8B'].retrieved_abs)} / {pct(mac['0.8B'].retrieved_content)} | "
         f"| {pct(mac['9B'].retrieved_abs)} / {pct(mac['9B'].retrieved_content)} |")
L.append("")
reach = df.dropna(subset=["reads95_dense"])
for mo in ("0.8B", "9B"):
    g = df[df.model == mo]
    sm = g.groupby("review")[["sens_abs_dense", "sens_abs_boolean"]].mean()
    diff = sm.sens_abs_dense - sm.sens_abs_boolean
    rr = reach[reach.model == mo]
    med = rr.groupby("seed")[["reads95_dense", "reads95_dense_judged", "reads95_boolean"]].median().mean()
    tot = g.groupby("seed")[["read_both", "kept_boolean", "listed_kept", "listed_included_kept"]].sum().mean()
    L += [f"## {mo}", "",
          f"- dense - Boolean sensitivity abs per review (seed mean): better {(diff > 1e-9).sum()}, worse "
          f"{(diff < -1e-9).sum()}, equal {(diff.abs() <= 1e-9).sum()}; mean {100 * diff.mean():+.1f} "
          f"(range {100 * diff.min():+.1f} to {100 * diff.max():+.1f})",
          f"- Reads for 95% abs, median over {rr.review.nunique()} reviews: dense {med.reads95_dense:,.0f} (judged only "
          f"{med.reads95_dense_judged:,.0f}), Boolean {med.reads95_boolean:,.0f}",
          f"- Records read with the Boolean search also read with the dense search (pooled): "
          f"{100 * tot.read_both / tot.kept_boolean:.1f}%",
          f"- Cochrane-listed unjudged records read: {tot.listed_kept:.0f} of {len(LISTED)} "
          f"({tot.listed_included_kept:.0f} of {len(LISTED_INC)} included-study reports); share of the unjudged records "
          f"read: {100 * tot.listed_kept / g.groupby('seed').kept_dense_unjudged.sum().mean():.1f}%", ""]
r8, r9 = reach[reach.model == "0.8B"], reach[reach.model == "9B"]
a = r8.groupby("review").reads95_dense.mean().reindex(r9.review)
L.append(f"9B fewer dense reads for 95% than the 0.8B (seed mean) on {(r9.set_index('review').reads95_dense < a).sum()} "
         f"of {len(r9)} reviews")
L += ["", "## Venn regions (totals over the 20 reviews; 0.8B mean over seeds)", "", regm.to_markdown(), "",
      f"Totals: B {len(B):,} ({len(INC)} incl.), D {len(D):,}, read behind the 9B {len(M9):,}, behind the 0.8B "
      f"{np.mean([len(sets[s][1]) for s in (1, 2, 3)]):,.0f}; listed {len(LISTED)}",
      f"Subtask 1 includes (20 reviews): abs {len(S1['abs'] & {k for k in S1['abs'] if k[0] in revs}):,}, in B "
      f"{len(S1['abs'] & B):,}, in D {len(S1['abs'] & D):,}, in D - B {len(S1['abs'] & (D - B)):,}, in neither "
      f"{len({k for k in S1['abs'] if k[0] in revs} - B - D):,}; content in D - B {len(S1['content'] & (D - B)):,}, "
      f"in neither {len({k for k in S1['content'] if k[0] in revs} - B - D):,}"]
sp = [json.loads(x) for x in open(R / RUN9 / "vllm_dense/speed.jsonl")]
L.append(f"9B speed: {sum(x['records'] for x in sp) / sum(x['seconds'] for x in sp):.1f} rec/s per GPU over "
         f"{sum(x['records'] for x in sp):,} records")
(OUT / "cont_report.md").write_text("\n".join(L) + "\n")
print("\n".join(L))
