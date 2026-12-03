"""Decision model vs Qwen3-Reranker, same recipe (FINDINGS 44, 46; user 2026-11-30: ablation table in the paper).

Per size group (0.6B/0.8B, 4B, 8B/9B) four systems: Qwen3-Reranker zero-shot and fine-tuned with our recipe (Cochrane
stage 1, DTA stage 2, continued adapter, last step), and OneJev untrained and fine-tuned (the same recipe). Reads the
cached vLLM score files only (no scoring). Test = test + test_other (31 reviews; content level 28); val = 17 reviews.
Seeds: per-review mean over the seeds that exist (0.6B/0.8B fine-tuned: 3; others 1). Missing runs (8B reranker) are
skipped, so rerun when they arrive. Metrics: release/screener/metrics.py (ties by record_id), paired 95% bootstrap CI.
rec/s: seed 1 on the val reviews, mean over reviews of the per-review speed (speed_reviews.jsonl: each review alone,
prefix cache reset), as Table tab:main and release/notebooks/4_serve_vllm.ipynb.

Output: results/reranker_ablation/{per_review.csv, summary.csv, paired.csv, rows.tex}
"""
import json, sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "release"))
from screener.metrics import holm, paired, per_review, randomization_p  # noqa: E402

OUT = ROOT / "results/reranker_ablation"
OUT.mkdir(parents=True, exist_ok=True)
C = "final/{size}_cochrane_lr0.0001_dta_cont_seed{s}"
GROUPS = {
    "0.6B/0.8B": {"rr_zs": ["baselines/qwen3-reranker-0.6b"],
                  "rr_ft": [f"baselines/qwen3-reranker-0.6b-ft-cont_seed{s}" for s in (1, 2, 3)],
                  "dm_un": ["final/base_0.8B_seed0"],
                  "dm_ft": [C.format(size="0.8B", s=s) for s in (1, 2, 3)]},
    "4B": {"rr_zs": ["baselines/qwen3-reranker-4b"], "rr_ft": ["baselines/qwen3-reranker-4b-ft-cont_seed1"],
           "dm_un": ["final/base_4B_seed0"], "dm_ft": [C.format(size="4B", s=1)]},
    "8B/9B": {"rr_zs": ["baselines/qwen3-reranker-8b"], "rr_ft": ["baselines/qwen3-reranker-8b-ft-cont_seed1"],
              "dm_un": ["final/base_9B_seed0"], "dm_ft": [C.format(size="9B", s=1)]},
}
NAMES = {"rr_zs": "Qwen3-Reranker, zero-shot", "rr_ft": "Qwen3-Reranker, fine-tuned",
         "dm_un": "OneJev, untrained", "dm_ft": "OneJev, fine-tuned (ours)"}
SPLITS = {"val": ["val"], "test": ["test", "test_other"]}


def scores(run, split):
    fs = [ROOT / "runs" / run / "vllm" / f"{s}_scores.jsonl" for s in SPLITS[split]]
    return pd.concat(pd.read_json(f, lines=True) for f in fs) if all(f.exists() for f in fs) else None


def speed(run):  # mean over the val reviews of the per-review speed (each review alone, prefix cache reset; as Table tab:main)
    f = ROOT / "runs" / run / "vllm" / "speed_reviews.jsonl"
    if not f.exists():
        return None
    last = {}
    for line in open(f):
        d = json.loads(line)
        if d.get("split") == "val":   # user 2026-12-01: speed on the val reviews (Table tab:reranker is val only)
            last[d["review_id"]] = d["records"] / d["seconds"]
    if not last:
        return None
    assert len(last) == 17, run
    return sum(last.values()) / len(last)


per, spd = [], {}
for g, systems in GROUPS.items():
    for key, runs in systems.items():
        for split in SPLITS:
            frames = [per_review(s) for s in (scores(r, split) for r in runs) if s is not None]
            if not frames:
                continue
            m = pd.concat(frames).groupby(["level", "review_id", "metric"], as_index=False).value.mean()
            per.append(m.assign(group=g, system=key, split=split, seeds=len(frames)))
        spd[(g, key)] = speed(runs[0])
per = pd.concat(per)
per.to_csv(OUT / "per_review.csv", index=False)

summ = per.groupby(["group", "system", "split", "level", "metric", "seeds"]).value.mean().unstack(["split", "level", "metric"])
summ.columns = [" ".join(c) for c in summ.columns]
summ = summ.reset_index()
summ["rec/s"] = [spd[(g, k)] for g, k in zip(summ.group, summ.system)]
summ.round(1).to_csv(OUT / "summary.csv", index=False)

pairs = []
for g in GROUPS:
    for a, b in (("rr_ft", "dm_ft"), ("rr_zs", "dm_un"), ("rr_ft", "rr_zs"), ("dm_ft", "dm_un")):
        for split in SPLITS:
            pa = per[(per.group == g) & (per.system == a) & (per.split == split)]
            pb = per[(per.group == g) & (per.system == b) & (per.split == split)]
            if len(pa) and len(pb):
                pairs.append(paired(pa, pb).reset_index().assign(group=g, sysA=a, sysB=b, split=split))
pairs = pd.concat(pairs)
pairs.to_csv(OUT / "paired.csv", index=False)

# Markers (user 2026-12-01, as Table tab:main): fine-tuned ours vs fine-tuned reranker of its size group on the val
# reviews, paired randomization test over reviews (per-review means over seeds), Holm over the 18 comparisons
# (3 groups x 2 levels x 3 metrics). sigup on ours = ours significantly better, sigdown = significantly worse.
TABLE_METRICS = ["MAP", "WSS@95%", "TNR@95%"]
mk = []
for g in GROUPS:
    a = per[(per.group == g) & (per.system == "dm_ft") & (per.split == "val")]
    b = per[(per.group == g) & (per.system == "rr_ft") & (per.split == "val")]
    for (lvl, m), ga in a[a.metric.isin(TABLE_METRICS)].groupby(["level", "metric"]):
        gb = b[(b.level == lvl) & (b.metric == m)].set_index("review_id").value
        d = (ga.set_index("review_id").value - gb).dropna()
        mk.append({"group": g, "level": lvl, "metric": m, "n": len(d), "ours-reranker": round(d.mean(), 1),
                   "ours>reranker": f"{(d > 0).sum()}/{len(d)}", "p": randomization_p(d.values)})
mk = pd.DataFrame(mk)
mk["p Holm"] = holm(mk.p)
mk[["p", "p Holm"]] = mk[["p", "p Holm"]].round(4)
assert len(mk) == 18, len(mk)
mk.to_csv(OUT / "markers_val.csv", index=False)
sig = {(r.group, r.level, r.metric): (r"\sigup" if r["ours-reranker"] > 0 else r"\sigdown")
       for _, r in mk.iterrows() if r["p Holm"] < 0.05}

# LaTeX rows (user 2026-12-01: val only, with TNR@95%; test numbers stay in paired.csv for the text):
# group | system | abstract MAP, WSS@95%, TNR@95% | content MAP, WSS@95%, TNR@95% | rec/s (val reviews)
COLS = [(lv, m) for lv in ("abstract", "final") for m in TABLE_METRICS]
lines = []
for g in GROUPS:
    rows = summ[summ.group == g].set_index("system")
    for k in NAMES:
        if k in rows.index and pd.notna(rows.loc[k, "val abstract MAP"]):
            r = rows.loc[k]
            cells = [f"{r[f'val {lv} {m}']:.1f}" + (sig.get((g, lv, m), "") if k == "dm_ft" else "") for lv, m in COLS]
            cells += [f"{r['rec/s']:.0f}" if pd.notna(r["rec/s"]) else "--"]
        else:
            cells = ["--"] * (len(COLS) + 1)
        lines.append(f"    {g} & {NAMES[k]} & " + " & ".join(cells) + r" \\")
    lines.append(r"    \midrule")
(OUT / "rows.tex").write_text("\n".join(lines[:-1]) + "\n")
print(summ.round(1).to_string(index=False))
print(mk.to_string(index=False))
print(pairs[(pairs.sysA == "rr_ft") & (pairs.sysB == "dm_ft")].to_string(index=False))
