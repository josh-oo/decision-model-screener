"""Ablation: published criterion questions (Akinseloyin et al. 2024) vs our single question (user, 2026-12-03).

  .venv/bin/python scripts/akinseloyin_ablation.py

Per model two rows on the 31 CLEF TAR 2019 test reviews (test + test_other; content level: reviews with content-level
includes): (1) the single question (criteria as state, record as question; runs/final/<run>/vllm/<split>_scores.jsonl;
Jev: results/jev_release/per_review_all_systems_by_type.csv), (2) their questions (Appendix A of the paper's
supplement, results/critq/questions_akinseloyin_<split>.json), each asked about the record alone, combined with their
rule: the mean of P(yes) over the review's questions (user 2026-12-03: their rule only). Ranking ties by record_id.
Models: OneJev 0.8B/4B/9B untrained and fine-tuned (0.8B: per-review mean over seeds 1-3), Jev (jev-1.14). Frozen
models, test scored once per configuration; the question set comes from outside, nothing was chosen on test.
Markers: their questions vs the same model's single question, paired randomization test over reviews, Holm over all
comparisons in the table (7 models x 2 levels x 3 metrics).
rec/s: single question from speed.jsonl (paper protocol: each review alone, prefix cache reset); their questions from
the per-review times in runs/critq/eval_akin_<run>_<split>.log (one vLLM instance, chunks of 4,096 pairs, the record as
the cached prefix; whole seconds). Same GPU and vLLM settings, not the same timing protocol. Mean over the 31
reviews of the per-review speed, as Table tab:main.
Output: results/akinseloyin_ablation/{per_review.csv, summary.csv, markers.csv, rows.tex}
"""
import json, re, sys
from pathlib import Path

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
        for rid, _, t in re.findall(r"(CD\d+): (\d+) pairs in (\d+)s", (ROOT / f"runs/critq/eval_akin_{run}_{sp}.log").read_text()):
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
mk.to_csv(OUT / "markers.csv", index=False)
sig = {(r.group, r.model, r.level, r.metric): (r"\sigup" if r["questions-single"] > 0 else r"\sigdown")
       for _, r in mk.iterrows() if r["p Holm"] < 0.05}

# rows: model | MAP | WSS@95% | TNR@95% (abstract/content) | rec/s; their questions as an indented row with markers
mean = per.groupby(["group", "model", "format", "level", "metric"]).value.mean()
lines, prev = [], None
for g, name, _ in MODELS:
    if prev is not None and g != prev:
        lines.append(r"    \midrule")
    prev = g
    for fmt in ("single", "questions"):
        label = name if fmt == "single" else r"\quad their questions"
        if name == "fine-tuned":
            label = r"\quad fine-tuned" if fmt == "single" else r"\qquad their questions"
        cells = []
        for m in METRICS:
            v = [f"{mean[(g, name, fmt, lv, m)]:.1f}" + (sig.get((g, name, lv, m), "") if fmt == "questions" else "")
                 for lv in ("abstract", "final")]
            cells.append("/".join(v))
        s = spd[(g, name)][0 if fmt == "single" else 1]
        cells.append(f"{s:.0f}" if s else "--")
        lines.append(f"    {label} & " + " & ".join(cells) + r" \\")
(OUT / "rows.tex").write_text("\n".join(lines) + "\n")
print(mean.unstack(["level", "metric"])[[(lv, m) for lv in ("abstract", "final") for m in METRICS]].round(1).to_string())
print({k: tuple(round(x) if x else x for x in v) for k, v in spd.items()})
print(mk.to_string(index=False))
