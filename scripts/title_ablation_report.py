"""Input ablation "review title + criteria" vs criteria only (user, 2026-12-01; reported 2026-12-03: 0.8B row in
Table tab:main, all sizes in the appendix). Same recipe, seeds and records; only the review state changes
(scripts/add_review_title.py). From cached vLLM scores only: runs/title/<run>/vllm (title models, title + criteria),
vllm_notitle / vllm_titleonly (title models served with criteria only / title only; val), runs/final/<run>/vllm (paper
models) and vllm_titletext (paper 0.8B served with the title as a text line before the criteria; val, runs/abbrev-diag.sh).
0.8B = per-review mean over seeds 1-3 (title only: seed 1); 4B, 9B seed 1. Paired: title minus criteria only, 95%
bootstrap CI over reviews (paired_bootstrap.paired, as base_report.py). Val chooses; test (31 reviews) is reported once.

  .venv/bin/python scripts/title_ablation_report.py   -> results/title_ablation/{summary.csv,paired.csv,report.md}
"""
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "release"))
from paired_bootstrap import paired  # noqa: E402
from screener.metrics import per_review  # noqa: E402

OUT = ROOT / "results/title_ablation"
OUT.mkdir(parents=True, exist_ok=True)
SEEDS = {"0.8B": (1, 2, 3), "4B": (1,), "9B": (1,)}
METRICS = ["MAP", "WSS@95%", "TNR@95%"]
VARIANTS = {"criteria (paper)": ("runs/final", "vllm"), "title + criteria": ("runs/title", "vllm"),
            "title model, criteria only": ("runs/title", "vllm_notitle"),
            "title model, title only": ("runs/title", "vllm_titleonly"),
            "paper model, title as text": ("runs/final", "vllm_titletext")}


def load(size, variant, split):
    base, sub = VARIANTS[variant]
    splits = ["test", "test_other"] if split == "test" else ["val"]
    frames = []
    for s in SEEDS[size]:
        files = [ROOT / base / f"{size}_cochrane_lr0.0001_dta_cont_seed{s}" / sub / f"{sp}_scores.jsonl" for sp in splits]
        if all(f.exists() for f in files):
            frames.append(per_review(pd.concat(pd.read_json(f, lines=True) for f in files)))
    if not frames:
        return None, 0
    pr = pd.concat(frames).groupby(["level", "review_id", "metric"], as_index=False).value.mean()
    return pr[pr.metric.isin(METRICS)], len(frames)


rows, pairs = [], []
for split in ("val", "test"):
    for size in SEEDS:
        ref, _ = load(size, "criteria (paper)", split)
        for v in VARIANTS:
            pr, n = load(size, v, split)
            if pr is None:
                continue
            m = pr.groupby(["level", "metric"]).value.mean()
            rows.append({"split": split, "size": size, "input": v, "seeds": n,
                         **{f"{k[1]} {'abs' if k[0] == 'abstract' else 'content'}": round(x, 1) for k, x in m.items()}})
            if v != "criteria (paper)":
                pairs.append(paired(pr, ref).reset_index().assign(split=split, size=size, input=v))
summ = pd.DataFrame(rows)
pairs = pd.concat(pairs)
summ.to_csv(OUT / "summary.csv", index=False)
pairs.to_csv(OUT / "paired.csv", index=False)
md = ["# Review title + criteria vs criteria only", "", "Written by scripts/title_ablation_report.py (cached vLLM scores).",
      "", "## Macro means (%)", "", summ.to_markdown(index=False), "",
      "## Paired, variant minus the paper model (criteria only), 95% bootstrap CI over reviews", "",
      pairs[pairs.metric.isin(["MAP", "WSS@95%"])][["split", "size", "input", "level", "metric", "A", "B", "A-B", "CI low",
                                                     "CI high", "A>B"]].to_markdown(index=False), ""]
(OUT / "report.md").write_text("\n".join(md))
print("\n".join(md))

# Appendix table rows (tab:title): val MAP / WSS@95% and test MAP / WSS@95%, each cell abstract/content.
LABEL = {"criteria (paper)": "criteria", "title + criteria": "title + criteria", "title model, criteria only":
         "\\quad served with criteria only", "title model, title only": "\\quad served with title only",
         "paper model, title as text": "criteria model, title as text"}
s = summ.set_index(["split", "size", "input"])
tex = []
for size in SEEDS:
    if tex:
        tex.append("    \\midrule")
    for i, v in enumerate(VARIANTS):
        if ("val", size, v) not in s.index:
            continue
        cells = []
        for split in ("val", "test"):
            for m in ("MAP", "WSS@95%"):
                k = (split, size, v)
                cells.append(f"{s.loc[k, m + ' abs']:.1f}/{s.loc[k, m + ' content']:.1f}" if k in s.index else "--")
        seeds = s.loc[("val", size, v), "seeds"]
        note = "" if seeds == len(SEEDS[size]) else f"$^{{s{seeds}}}$"
        tex.append(f"    {size if i == 0 else ''} & {LABEL[v]}{note} & " + " & ".join(cells) + " \\\\")
(OUT / "rows.tex").write_text("\n".join(tex) + "\n")
print("\n".join(tex))
