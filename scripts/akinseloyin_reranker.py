"""Per-criterion questions (Akinseloyin et al. 2024): Qwen3-Reranker vs OneJev (user, 2026-12-03: same evaluation as
Table tab:qa for the reranker, to show what the decision model adds).

  .venv/bin/python scripts/akinseloyin_reranker.py

Per size group (0.6B/0.8B, 4B) the four systems of Table tab:reranker, each with their questions on the 31
test reviews (test + test_other; content level: reviews with content-level includes), combined with their rule (mean
of P(yes)). Reranker answers: scripts/critq_score_reranker.py (runs/critq/reranker-*/answers.jsonl); OneJev answers:
scripts/critq_score.py (runs/critq/<run>/answers.jsonl, as scripts/akinseloyin_ablation.py). Single question (the
review's criteria as one query/question): runs/{baselines,final}/<run>/vllm/<split>_scores.jsonl. 0.6B/0.8B fine-tuned:
seed 1 (user 2026-12-03: 0.6B only as the test, then 4B,
the comparable size; no 8B/9B, no further 0.6B seeds). Frozen models, test scored once per configuration.
Markers: fine-tuned OneJev - fine-tuned reranker with their questions, paired randomization test over reviews, Holm
within each size group over 2 levels x 3 metrics (markers.csv; the 0.6B group is a one-seed test, the 4B the result). Also the change from the single question to their questions per
system, and OneJev's change minus the reranker's (transfer.csv, same test and Holm).
Output: results/akinseloyin_reranker/{per_review.csv, summary.csv, markers.csv, transfer.csv, rows.tex}
"""
import json, re, sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "release"))
from screener.metrics import holm, per_review, randomization_p  # noqa: E402

OUT = ROOT / "results/akinseloyin_reranker"
OUT.mkdir(parents=True, exist_ok=True)
SPLITS = ("test", "test_other")
METRICS = ["MAP", "WSS@95%", "TNR@95%"]
C = "{size}_cochrane_lr0.0001_dta_cont_seed{s}"
# per system: (row label, [(single-question run dir under runs/, answer cache under runs/critq/, speed log stem)])
GROUPS = {
    "0.6B/0.8B": {
        "rr_zs": ("Reranker-0.6B", [("baselines/qwen3-reranker-0.6b", "reranker-0.6b", "eval_rr_reranker-0.6b")]),
        "rr_ft": (r"\quad fine-tuned", [(f"baselines/qwen3-reranker-0.6b-ft-cont_seed{s}", f"reranker-0.6b-ft-cont_seed{s}",
                                         f"eval_rr_reranker-0.6b-ft-cont_seed{s}") for s in (1,)]),
        "dm_un": ("OneJev-0.8B", [("final/base_0.8B_seed0", "base_0.8B_seed0", "eval_akin_base_0.8B_seed0")]),
        "dm_ft": (r"\quad fine-tuned", [(f"final/{C.format(size='0.8B', s=s)}", C.format(size="0.8B", s=s),
                                         f"eval_akin_{C.format(size='0.8B', s=s)}") for s in (1,)])},
    "4B": {
        "rr_zs": ("Reranker-4B", [("baselines/qwen3-reranker-4b", "reranker-4b", "eval_rr_reranker-4b")]),
        "rr_ft": (r"\quad fine-tuned", [("baselines/qwen3-reranker-4b-ft-cont_seed1", "reranker-4b-ft-cont_seed1",
                                         "eval_rr_reranker-4b-ft-cont_seed1")]),
        "dm_un": ("OneJev-4B", [("final/base_4B_seed0", "base_4B_seed0", "eval_akin_base_4B_seed0")]),
        "dm_ft": (r"\quad fine-tuned", [(f"final/{C.format(size='4B', s=1)}", C.format(size="4B", s=1),
                                         f"eval_akin_{C.format(size='4B', s=1)}")])},
}
Q = {}
for sp in SPLITS:
    Q.update({k: v for k, v in json.loads((ROOT / f"results/critq/questions_akinseloyin_{sp}.json").read_text()).items()
              if not k.startswith("_")})
labels = pd.concat(pd.read_json(ROOT / f"runs/final/base_0.8B_seed0/vllm/{sp}_scores.jsonl", lines=True)
                   for sp in SPLITS)[["review_id", "record_id", "label_abstract", "label_final"]]
n_rec = labels.groupby("review_id").size()


def questions_scores(cache):
    f = ROOT / f"runs/critq/{cache}/answers.jsonl"
    if not f.exists():
        return None
    a = pd.read_json(f, lines=True).drop_duplicates(["record_id", "question"], keep="last").set_index(
        ["record_id", "question"]).p_yes
    out = []
    for rid, g in labels.groupby("review_id"):
        P = pd.DataFrame({q: a.reindex(list(zip(g.record_id, [q] * len(g)))).values for _, _, q in Q[rid]})
        if P.isna().any().any():
            return None  # not complete yet
        out.append(g.assign(p=P.mean(axis=1).values))
    return pd.concat(out)


def single_scores(run):
    fs = [ROOT / f"runs/{run}/vllm/{sp}_scores.jsonl" for sp in SPLITS]
    return pd.concat(pd.read_json(f, lines=True) for f in fs) if all(f.exists() for f in fs) else None


def speed_questions(stem):  # mean over the 31 reviews of records / s (per-review times of the scoring run)
    rps = {}
    for sp in SPLITS:
        f = ROOT / f"runs/critq/logs/{stem}_{sp}.log"
        if f.exists():
            for rid, _, t in re.findall(r"(CD\d+): (\d+) pairs in (\d+)s", f.read_text()):
                rps[rid] = n_rec[rid] / max(int(t), 1)
    return sum(rps.values()) / len(rps) if len(rps) == 31 else None


per, spd = [], {}
for g, systems in GROUPS.items():
    for key, (label, runs) in systems.items():
        for fmt, fn in (("single", lambda r: single_scores(r[0])), ("questions", lambda r: questions_scores(r[1]))):
            s = [fn(r) for r in runs]
            if any(x is None for x in s):
                print("missing", g, key, fmt)
                continue
            d = pd.concat(per_review(x) for x in s)
            d = d.groupby(["level", "review_id", "metric"], as_index=False).value.mean()
            per.append(d.assign(group=g, system=key, format=fmt, seeds=len(runs)))
        spd[(g, key)] = speed_questions(runs[0][2])
per = pd.concat(per)
per = per[per.metric.isin(METRICS)]
per.to_csv(OUT / "per_review.csv", index=False)
mean = per.groupby(["group", "system", "format", "level", "metric"]).value.mean()
mean.round(1).to_csv(OUT / "summary.csv")


def pivot(sys_, fmt):
    return per[(per.system == sys_) & (per.format == fmt)].set_index(["group", "level", "metric", "review_id"]).value


mk, tr = [], []
for g in GROUPS:
    for lvl in ("abstract", "final"):
        for m in METRICS:
            def v(s, f):
                x = pivot(s, f)
                return x.loc[(g, lvl, m)] if (g, lvl, m) in x.index.droplevel(3) else None
            dq, rq, ds, rs = v("dm_ft", "questions"), v("rr_ft", "questions"), v("dm_ft", "single"), v("rr_ft", "single")
            if dq is None or rq is None:
                continue
            d = (dq - rq).dropna()
            mk.append({"group": g, "level": lvl, "metric": m, "n": len(d), "ours-rr": round(d.mean(), 1),
                       "ours>rr": f"{(d > 0).sum()}/{len(d)}", "p": randomization_p(d.values)})
            if ds is not None and rs is not None:
                dd = ((dq - ds) - (rq - rs)).dropna()
                tr.append({"group": g, "level": lvl, "metric": m, "n": len(dd),
                           "ours q-single": round((dq - ds).mean(), 1), "rr q-single": round((rq - rs).mean(), 1),
                           "diff": round(dd.mean(), 1), "p": randomization_p(dd.values)})
for rows, name in ((mk, "markers.csv"), (tr, "transfer.csv")):
    df = pd.DataFrame(rows)
    if len(df):
        df["p Holm"] = pd.concat([holm(g.p) for _, g in df.groupby("group", sort=False)])
        df[["p", "p Holm"]] = df[["p", "p Holm"]].round(4)
        df.to_csv(OUT / name, index=False)
        print(df.to_string(index=False))

# rows as Table tab:reranker / tab:qa: label | MAP | WSS@95% | TNR@95% (abstract/content) | rec/s; their questions
lines = []
for i, (g, systems) in enumerate(GROUPS.items()):
    if i:
        lines.append(r"    \midrule")
    for key, (label, _) in systems.items():
        if (g, key, "questions", "abstract", "MAP") not in mean.index:
            continue
        cells = ["/".join(f"{mean[(g, key, 'questions', lv, m)]:.1f}" for lv in ("abstract", "final")) for m in METRICS]
        s = spd[(g, key)]
        cells.append(f"{s:.0f}" if s else "--")
        lines.append(f"    {label} & " + " & ".join(cells) + r" \\")
(OUT / "rows.tex").write_text("\n".join(lines) + "\n")
print(mean.unstack(["format", "level", "metric"]).round(1).to_string())
print({k: round(v) if v else v for k, v in spd.items()})
