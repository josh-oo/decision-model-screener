"""Ablation: published criterion questions (Akinseloyin et al. 2024) vs our single question (user, 2026-12-03).

  .venv/bin/python scripts/akinseloyin_ablation.py

Per model two rows on the 31 CLEF TAR 2019 test reviews (test + test_other; content level: reviews with content-level
includes): (1) the single question (criteria as state, record as question; runs/final/<run>/vllm/<split>_scores.jsonl;
Jev: results/jev_release/per_review_all_systems_by_type.csv), (2) their questions (Appendix A of the paper's
supplement, results/critq/questions_akinseloyin_<split>.json), each asked about the record alone, combined with their
rule: the mean of P(yes) over the review's questions (user 2026-12-03: their rule only). Ranking ties by record_id.
Models: OneJev 0.8B/4B/9B untrained and fine-tuned (0.8B: per-review mean over seeds 1-3), Jev (jev-1.14). Frozen
models, test scored once per configuration; the question set comes from outside, nothing was chosen on test.
Markers (user 2026-12-03: show that fine-tuning on the single-question format also helps on their questions): fine-tuned
vs untrained OneJev of the same size, both with their questions, paired randomization test over reviews, Holm over the
3 sizes x 2 levels x 3 metrics (markers.csv). Their questions vs the same model's single question is kept in
markers_single.csv (Holm over 7 models x 2 levels x 3 metrics), not shown in the table.
rec/s: single question from speed.jsonl (paper protocol: each review alone, prefix cache reset); their questions from
the per-review times in runs/critq/logs/eval_akin_<run>_<split>.log (one vLLM instance, chunks of 4,096 pairs, the record as
the cached prefix; whole seconds). Same GPU and vLLM settings, not the same timing protocol. Mean over the 31
reviews of the per-review speed, as Table tab:main.
Their full system (Appendix C of their supplement, abstract level) vs our fine-tuned models: vs_published.csv.
The models of Table tab:main (single question) vs the same published results: vs_published_single.csv (2026-12-11).
Column "p Holm 30" in markers.csv, vs_published.csv and vs_published_single.csv: Holm over these 30 tests together, the
correction the paper reports for Appendix app:qa (2026-12-14).
Output: results/akinseloyin_ablation/{per_review.csv, summary.csv, markers.csv, vs_published.csv,
vs_published_single.csv, rows.tex}
"""
import json, re, sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "release"))
from screener.metrics import holm, per_review, randomization_p  # noqa: E402

OUT = ROOT / "results/akinseloyin_ablation"
OUT.mkdir(parents=True, exist_ok=True)
SPLITS = ("test", "test_other")
METRICS = ["MAP", "WSS@95%", "TNR@95%"]
FT = "{size}_cochrane_lr0.0001_dta_cont_seed{s}"
MODELS = [  # (group, name, runs, answer caches)
    ("0.8B", "OneJev-0.8B", ["base_0.8B_seed0"]),
    ("0.8B", "fine-tuned", [FT.format(size="0.8B", s=s) for s in (1, 2, 3)]),
    ("4B", "OneJev-4B", ["base_4B_seed0"]),
    ("4B", "fine-tuned", [FT.format(size="4B", s=1)]),
    ("9B", "OneJev-9B", ["base_9B_seed0"]),
    ("9B", "fine-tuned", [FT.format(size="9B", s=1)]),
    ("Jev", "Jev", ["jev-1.14"]),
]
Q = {}
for sp in SPLITS:
    Q.update({k: v for k, v in json.loads((ROOT / f"results/critq/questions_akinseloyin_{sp}.json").read_text()).items()
              if not k.startswith("_")})
labels = pd.concat(pd.read_json(ROOT / f"runs/final/base_0.8B_seed0/vllm/{sp}_scores.jsonl", lines=True)
                   for sp in SPLITS)[["review_id", "record_id", "label_abstract", "label_final"]]


def questions_scores(cache):
    a = pd.read_json(ROOT / f"runs/critq/{cache}/answers.jsonl", lines=True).drop_duplicates(
        ["record_id", "question"], keep="last").set_index(["record_id", "question"]).p_yes
    out = []
    for rid, g in labels.groupby("review_id"):
        qs = [q for _, _, q in Q[rid]]
        P = pd.DataFrame({q: a.reindex(list(zip(g.record_id, [q] * len(g)))).values for q in qs})
        assert not P.isna().any().any(), (cache, rid)
        out.append(g.assign(p=P.mean(axis=1).values))
    return pd.concat(out)


def single_scores(run):
    return pd.concat(pd.read_json(ROOT / f"runs/final/{run}/vllm/{sp}_scores.jsonl", lines=True) for sp in SPLITS)


def speed_single(run):  # mean over the 31 reviews of the per-review speed (as Table tab:main)
    last = {}
    for d in map(json.loads, open(ROOT / f"runs/final/{run}/vllm/speed_reviews.jsonl")):
        if d["split"] in SPLITS:
            last[d["review_id"]] = d["records"] / d["seconds"]
    assert len(last) == 31, run
    return sum(last.values()) / len(last)


n_rec = labels.groupby("review_id").size()


def speed_questions(run):
    rps = {}
    for sp in SPLITS:
        for rid, _, t in re.findall(r"(CD\d+): (\d+) pairs in (\d+)s", (ROOT / f"runs/critq/logs/eval_akin_{run}_{sp}.log").read_text()):
            rps[rid] = n_rec[rid] / max(int(t), 1)
    assert len(rps) == 31, run
    return sum(rps.values()) / len(rps)


per, spd = [], {}
jev = pd.read_csv(ROOT / "results/jev_release/per_review_all_systems_by_type.csv").query("system == 'Jev'")
jev = jev.assign(level=jev.level.replace({"content": "final"}))
for g, name, runs in MODELS:
    key = (g, name)
    if g == "Jev":
        s1 = jev[["level", "review_id", "metric", "value"]]
        sq = per_review(questions_scores("jev-1.14"))
        spd[key] = (None, None)
    else:
        s1 = pd.concat(per_review(single_scores(r)) for r in runs)
        sq = pd.concat(per_review(questions_scores(r)) for r in runs)
        spd[key] = (speed_single(runs[0]), speed_questions(runs[0]))
    for fmt, d in (("single", s1), ("questions", sq)):
        d = d.groupby(["level", "review_id", "metric"], as_index=False).value.mean()
        per.append(d.assign(group=g, model=name, format=fmt, seeds=len(runs)))
per = pd.concat(per)
per = per[per.metric.isin(METRICS + ["R@10%"])]
per.to_csv(OUT / "per_review.csv", index=False)
summ = per.groupby(["group", "model", "format", "level", "metric"], sort=False).value.agg(["mean", "count"]).round(1)
summ.to_csv(OUT / "summary.csv")

mk = []
for g, name, _ in MODELS:
    a = per[(per.group == g) & (per.model == name)]
    for (lvl, m), ga in a[(a.format == "questions") & a.metric.isin(METRICS)].groupby(["level", "metric"]):
        gb = a[(a.format == "single") & (a.level == lvl) & (a.metric == m)].set_index("review_id").value
        d = (ga.set_index("review_id").value - gb).dropna()
        mk.append({"group": g, "model": name, "level": lvl, "metric": m, "n": len(d),
                   "questions-single": round(d.mean(), 1), "questions>single": f"{(d > 0).sum()}/{len(d)}",
                   "p": randomization_p(d.values)})
mk = pd.DataFrame(mk)
mk["p Holm"] = holm(mk.p)
mk[["p", "p Holm"]] = mk[["p", "p Holm"]].round(4)
mk.to_csv(OUT / "markers_single.csv", index=False)

mk = []
q = per[(per.format == "questions") & per.metric.isin(METRICS)]
for g, name, _ in MODELS:
    if name != "fine-tuned":
        continue
    base = next(n for gg, n, _ in MODELS if gg == g and n != "fine-tuned")
    for (lvl, m), ga in q[(q.group == g) & (q.model == name)].groupby(["level", "metric"]):
        gb = q[(q.group == g) & (q.model == base) & (q.level == lvl) & (q.metric == m)].set_index("review_id").value
        d = (ga.set_index("review_id").value - gb).dropna()
        mk.append({"group": g, "model": name, "level": lvl, "metric": m, "n": len(d),
                   "ft-untrained": round(d.mean(), 1), "ft>untrained": f"{(d > 0).sum()}/{len(d)}",
                   "p": randomization_p(d.values)})
mk = pd.DataFrame(mk)
mk["p Holm"] = holm(mk.p)
mk_p = mk.p.copy()
mk[["p", "p Holm"]] = mk[["p", "p Holm"]].round(4)
mk.to_csv(OUT / "markers.csv", index=False)
sig = {(r.group, r.model, r.level, r.metric): (r"\sigup" if r["ft-untrained"] > 0 else r"\sigdown")
       for _, r in mk.iterrows() if r["p Holm"] < 0.05}

# Their full system (GPT QA Soft Composite ReRank = Both_ReRank) per review from Appendix C of their supplement
# (scripts/akinseloyin_appendix_c.py; means = Table 3). Their recall values fit abstract-level labels with the records
# without an abstract left out (23/31 reviews exact), not content level, so: abstract level only; their record sets
# differ slightly from ours (we keep every record). Fine-tuned models vs theirs, MAP and WSS@95%, paired randomization
# test over the 31 reviews, Holm over 3 sizes x 2 metrics (vs_published.csv).
pub = pd.read_csv(ROOT / "data/raw/akinseloyin2024qa/appendix_c.csv").query("variant == 'GPT QA Soft Composite ReRank'")
pub = pd.concat([pub.set_index("review").MAP.rename("MAP"), pub.set_index("review")["WSS@95"].rename("WSS@95%")],
                axis=1) * 100
assert len(pub) == 31
vp = []
for g, name, _ in MODELS:
    if name != "fine-tuned":
        continue
    for m in ("MAP", "WSS@95%"):
        ours = q[(q.group == g) & (q.model == name) & (q.level == "abstract") & (q.metric == m)].set_index("review_id").value
        d = (ours - pub[m]).dropna()
        assert len(d) == 31
        vp.append({"group": g, "metric": m, "ours": round(ours.mean(), 1), "theirs": round(pub[m].mean(), 1),
                   "ours-theirs": round(d.mean(), 1), "ours>theirs": f"{(d > 0).sum()}/{len(d)}",
                   "p": randomization_p(d.values)})
vp = pd.DataFrame(vp)
vp["p Holm"] = holm(vp.p)
vp_p = vp.p.copy()
vp[["p", "p Holm"]] = vp[["p", "p Holm"]].round(4)
vp.to_csv(OUT / "vs_published.csv", index=False)

# The models of Table tab:main (all criteria in one question) vs their published per-review results (2026-12-11, user:
# argue the missing rerun with the published per-review results). Same test and Holm family (3 sizes x 2 metrics); 95%
# bootstrap CI over the reviews as in paired_bootstrap.paired. Same caveat: their record sets differ slightly.
vs = []
for g, name, _ in MODELS:
    if name != "fine-tuned":
        continue
    for m in ("MAP", "WSS@95%"):
        ours = per[(per.format == "single") & (per.group == g) & (per.model == name) & (per.level == "abstract")
                   & (per.metric == m)].set_index("review_id").value
        d = (ours - pub[m]).dropna()
        assert len(d) == 31
        lo, hi = np.percentile(np.random.default_rng(0).choice(d.values, (10_000, len(d))).mean(1), [2.5, 97.5])
        vs.append({"group": g, "metric": m, "ours": round(ours.mean(), 1), "theirs": round(pub[m].mean(), 1),
                   "ours-theirs": round(d.mean(), 1), "CI low": round(lo, 1), "CI high": round(hi, 1),
                   "ours>theirs": f"{(d > 0).sum()}/{len(d)}", "p": randomization_p(d.values)})
vs = pd.DataFrame(vs)
vs["p Holm"] = holm(vs.p)
vs_p = vs.p.copy()
vs[["p", "p Holm"]] = vs[["p", "p Holm"]].round(4)
vs.to_csv(OUT / "vs_published_single.csv", index=False)

# One Holm family for the whole appendix section (2026-12-14, user TODO in app:qa: "many different holm corrections
# here maybe we can simplify it"): the 30 tests the section reports, markers.csv (18), vs_published.csv (6) and
# vs_published_single.csv (6), corrected together -> column "p Holm 30" in each file. The larger family is the
# stricter one; the per-file "p Holm" columns stay.
joint = holm(pd.concat([mk_p, vp_p, vs_p], keys=["mk", "vp", "vs"]))
assert len(joint) == 30, len(joint)
for key, frame, name in (("mk", mk, "markers.csv"), ("vp", vp, "vs_published.csv"), ("vs", vs, "vs_published_single.csv")):
    frame["p Holm 30"] = joint[key].round(4)
    frame.to_csv(OUT / name, index=False)

# rows: model | MAP | WSS@95% | TNR@95% (abstract/content) | rec/s; their questions only (the single question is in
# Table tab:main); model column as in tab:reranker. Fine-tuned cells whose difference from the untrained model of the
# same size: no markers or italics (user 2026-12-03: markers too wide, italics hardly visible); the caption names the
# non-significant cells (markers.csv).
assert all(r["ft-untrained"] > 0 for _, r in mk.iterrows() if r["p Holm"] < 0.05)
mean = per.groupby(["group", "model", "format", "level", "metric"]).value.mean()
lines, prev = [], None
for g, name, _ in MODELS:
    if prev is not None and g != prev:
        lines.append(r"    \midrule")
    prev = g
    label = r"\quad fine-tuned" if name == "fine-tuned" else name
    cells = []
    for m in METRICS:
        v = []
        for lv in ("abstract", "final"):
            x = f"{mean[(g, name, 'questions', lv, m)]:.1f}"
            v.append(x)
        cells.append("/".join(v))
    s = spd[(g, name)][1]
    cells.append(f"{s:.0f}" if s else "--")
    lines.append(f"    {label} & " + " & ".join(cells) + r" \\")
(OUT / "rows.tex").write_text("\n".join(lines) + "\n")
print(mean.unstack(["level", "metric"])[[(lv, m) for lv in ("abstract", "final") for m in METRICS]].round(1).to_string())
print({k: tuple(round(x) if x else x for x in v) for k, v in spd.items()})
print(mk.to_string(index=False))
print(vp.to_string(index=False))
print(vs.to_string(index=False))
