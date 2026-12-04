"""Diagnostic for the title ablation (user, 2026-12-01): is the title's gain the gain of a short summary in front of
the criteria? Score-only, val only. Source: the "Selection criteria" paragraph of each review's published abstract
(data/processed/cochrane_criteria.jsonl, field abstract_selection_criteria; all 17 val reviews have one, checked by
hand for wording about the finally included studies: none). Same rows/records/labels/order as
data/release/rows/benchmark/val; only state.review.criteria changes:
  data/release_abscrit_front/  "Selection criteria (summary): <abstract paragraph>\n" + full criteria   (variant A)
  data/release_abscrit_only/   <abstract paragraph> instead of the full criteria                         (variant B)
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "data/release/rows/benchmark"
short = {}
for line in open(ROOT / "data/processed/cochrane_criteria.jsonl"):
    d = json.loads(line)
    short[d["review"]] = (d.get("abstract_selection_criteria") or "").strip()
rows = [json.loads(l) for l in open(SRC / "val.jsonl")]
for name, f in [("release_abscrit_front", lambda s, c: f"Selection criteria (summary): {s}\n{c}"),
                ("release_abscrit_only", lambda s, c: s)]:
    out = ROOT / "data" / name / "rows/benchmark"
    out.mkdir(parents=True, exist_ok=True)
    with open(out / "val.jsonl", "w") as fo:
        for r in rows:
            rid = r["id"].split("|")[0]
            assert short[rid] and set(r["state"]["review"]) == {"criteria"}, rid
            c = f(short[rid], r["state"]["review"]["criteria"])
            fo.write(json.dumps({**r, "state": {**r["state"], "review": {"criteria": c}}}, ensure_ascii=False) + "\n")
    (out / "val.meta.jsonl").write_text((SRC / "val.meta.jsonl").read_text())
    print(name, len(rows))
