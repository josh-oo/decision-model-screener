"""Table tab:clef-only (appendix): training data ablation of the 0.8B on the 17 val reviews, from the vLLM val scores
(the models as served, same source as Table tab:reranker; user 2026-12-01).

Rows (3 seeds each, last step): ours = Cochrane -> CLEF TAR (continued adapter), Cochrane only (the stage-1 adapters
ours continues from), CLEF TAR only 1 epoch, CLEF TAR only 2,600 steps. Per review: mean over seeds. Markers as in
Table tab:main: each row vs ours, paired randomization test over reviews, Holm over the 18 comparisons of the table
(3 rows x 2 levels x 3 metrics); sigup = significantly better than ours, sigdown = worse.

Output: results/continued/clef_only_table.{csv,tex}, clef_only_markers.csv; prints the paired differences.
"""
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "release"))
from paired_bootstrap import paired  # noqa: E402
from screener.metrics import holm, per_review, randomization_p  # noqa: E402

OUT = ROOT / "results/continued"
ROWS = {"ours": ("Cochrane $\\rightarrow$ CLEF TAR (ours)", "0.8B_cochrane_lr0.0001_dta_cont_seed{s}"),
        "cochrane": ("Cochrane only (1 epoch)", "0.8B_cochrane_lr0.0001_seed{s}"),
        "clef1": ("CLEF TAR only, 1 epoch", "0.8B_base_dta_seed{s}"),
        "clef2600": ("CLEF TAR only, same steps", "0.8B_base_dta_2600steps_seed{s}")}
METRICS = ["MAP", "WSS@95%", "TNR@95%"]
COLS = [(lv, m) for lv in ("abstract", "final") for m in METRICS]

per = {}
for k, (_, pat) in ROWS.items():
    frames = [per_review(pd.read_json(ROOT / "runs/final" / pat.format(s=s) / "vllm/val_scores.jsonl", lines=True))
              for s in (1, 2, 3)]
    assert all(f.review_id.nunique() == 17 for f in frames)
    per[k] = pd.concat(frames).groupby(["level", "review_id", "metric"], as_index=False).value.mean()

mk = []
for k in ROWS:
    if k == "ours":
        continue
    print(f"== {k} - ours (val, vLLM)")
    print(paired(per[k], per["ours"]).to_string())
    for lv, m in COLS:
        a = per[k][(per[k].level == lv) & (per[k].metric == m)].set_index("review_id").value
        b = per["ours"][(per["ours"].level == lv) & (per["ours"].metric == m)].set_index("review_id").value
        d = (a - b).dropna()
        mk.append({"row": k, "level": lv, "metric": m, "n": len(d), "row-ours": round(d.mean(), 1),
                   "row>ours": f"{(d > 0).sum()}/{len(d)}", "p": randomization_p(d.values)})
mk = pd.DataFrame(mk)
mk["p Holm"] = holm(mk.p)
mk[["p", "p Holm"]] = mk[["p", "p Holm"]].round(4)
assert len(mk) == 18
mk.to_csv(OUT / "clef_only_markers.csv", index=False)
print(mk.to_string(index=False))
sig = {(r.row, r.level, r.metric): (r"\sigup" if r["row-ours"] > 0 else r"\sigdown")
       for _, r in mk.iterrows() if r["p Holm"] < 0.05}

summ = pd.DataFrame({k: {c: per[k][(per[k].level == c[0]) & (per[k].metric == c[1])].value.mean() for c in COLS}
                     for k in ROWS}).T
summ.round(1).to_csv(OUT / "clef_only_table.csv")
best = {c: summ[c].round(1).max() for c in COLS}
lines = []
for k, (name, _) in ROWS.items():
    cells = []
    for c in COLS:
        v = f"{summ.loc[k, c]:.1f}"
        cells.append((rf"\textbf{{{v}}}" if round(summ.loc[k, c], 1) == best[c] else v) + sig.get((k, *c), ""))
    lines.append(f"    {name} & STEPS & " + " & ".join(cells) + r" \\")
(OUT / "clef_only_table.tex").write_text("\n".join(lines) + "\n")
print(summ.round(1).to_string())
