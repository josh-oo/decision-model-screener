"""Split the stage-1 slot training data by label source, for the data ablation (FINDINGS entry 28).

  python scripts/split_stage1_sources.py

Input: data/processed/onejev/<BASE>/ (SYNERGY+ train reviews with abstract or final labels + Cochrane reviews).
Output, next to it, with the same row order and the same val files (symlinks):
  <BASE>__cochrane-only/   rows with label_source == "cochrane"
  <BASE>__synergy-only/    rows with label_source in {"abstract", "final"} (SYNERGY+)
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent / "data/processed/onejev"
BASE = "review-criteria__record-title+abstract__label-abstract_else_final__train-neg1__plus-cochrane-train_neg1__slot"
SPLITS = {"cochrane-only": {"cochrane"}, "synergy-only": {"abstract", "final"}}

src = ROOT / BASE
for name, sources in SPLITS.items():
    out = ROOT / f"{BASE}__{name}"
    out.mkdir(exist_ok=True)
    n = 0
    with open(src / "train.jsonl") as fr, open(src / "train.meta.jsonl") as fm, \
         open(out / "train.jsonl", "w") as wr, open(out / "train.meta.jsonl", "w") as wm:
        for row, meta in zip(fr, fm):
            m = json.loads(meta)
            assert json.loads(row)["id"] == f'{m["review_id"]}|{m["record_id"]}'
            if m["label_source"] in sources:
                wr.write(row); wm.write(meta); n += 1
    for f in ("val.jsonl", "val.meta.jsonl"):
        (out / f).unlink(missing_ok=True)
        (out / f).symlink_to(src / f)
    cfg = json.loads((src / "config.json").read_text())
    cfg["subset"] = f"{name}: label_source in {sorted(sources)} (scripts/split_stage1_sources.py)"
    (out / "config.json").write_text(json.dumps(cfg, indent=2) + "\n")
    print(name, n, "rows")
