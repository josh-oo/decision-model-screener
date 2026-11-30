"""Decision model vs Qwen3-Reranker, same recipe (FINDINGS 44, 46; user 2026-11-30: ablation table in the paper).

Per size group (0.6B/0.8B, 4B, 8B/9B) four systems: Qwen3-Reranker zero-shot and fine-tuned with our recipe (Cochrane
stage 1, DTA stage 2, continued adapter, last step), and OneJev untrained and fine-tuned (the same recipe). Reads the
cached vLLM score files only (no scoring). Test = test + test_other (31 reviews; content level 28); val = 17 reviews.
Seeds: per-review mean over the seeds that exist (0.6B/0.8B fine-tuned: 3; others 1). Missing runs (8B reranker) are
skipped, so rerun when they arrive. Metrics: release/screener/metrics.py (ties by record_id), paired 95% bootstrap CI.
rec/s: records / seconds of seed 1 over test + test_other (vLLM, per review, same settings; separate runs).

Output: results/reranker_ablation/{per_review.csv, summary.csv, paired.csv, rows.tex}
"""
import json, sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "release"))
from screener.metrics import paired, per_review  # noqa: E402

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


def speed(run):
    f = ROOT / "runs" / run / "vllm" / "speed.jsonl"
    if not f.exists():
        return None
    last = {}
    for line in open(f):
        d = json.loads(line)
        if d.get("split") in ("test", "test_other"):
            last[d["split"]] = d
    if len(last) < 2:
        return None
    return sum(d["records"] for d in last.values()) / sum(d["seconds"] for d in last.values())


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

# LaTeX rows: group | system | val MAP abs | test MAP abs, WSS@95% abs, MAP content, WSS@95% content | rec/s
COLS = ["val abstract MAP", "test abstract MAP", "test abstract WSS@95%", "test final MAP", "test final WSS@95%"]
lines = []
for g in GROUPS:
    rows = summ[summ.group == g].set_index("system")
    for k in NAMES:
        if k in rows.index:
            r = rows.loc[k]
            cells = [f"{r[c]:.1f}" for c in COLS] + [f"{r['rec/s']:.0f}" if pd.notna(r["rec/s"]) else "--"]
        else:
            cells = ["--"] * (len(COLS) + 1)
        lines.append(f"    {g} & {NAMES[k]} & " + " & ".join(cells) + r" \\")
    d = pairs[(pairs.group == g) & (pairs.sysA == "rr_ft") & (pairs.sysB == "dm_ft") & (pairs.split == "test")]
    if len(d):
        d = d.set_index(["level", "metric"])
        f = lambda lv, m: f"{d.loc[(lv, m), 'A-B']:+.1f} [{d.loc[(lv, m), 'CI low']:+.1f}, {d.loc[(lv, m), 'CI high']:+.1f}]"
        lines.append(f"    % {g} fine-tuned reranker - ours, test 31: MAP abs {f('abstract', 'MAP')}, WSS abs "
                     f"{f('abstract', 'WSS@95%')}, MAP content {f('final', 'MAP')}, WSS content {f('final', 'WSS@95%')}")
    lines.append(r"    \midrule")
(OUT / "rows.tex").write_text("\n".join(lines[:-1]) + "\n")
print(summ.round(1)[["group", "system", "seeds"] + COLS + ["rec/s"]].to_string(index=False))
print(pairs[(pairs.sysA == "rr_ft") & (pairs.sysB == "dm_ft")].to_string(index=False))
