"""Nested 1:k subsample of a stage-2 row set: per review, keep every include and k randomly chosen excludes per include
from the excludes already in the set (so the result is a subset of the same rows, in the same order).

  .venv/bin/python scripts/subsample_negatives.py SRC_DIR DST_DIR --ratio 1 [--seed 0]
"""
import argparse, json, random, collections
from pathlib import Path

ap = argparse.ArgumentParser()
ap.add_argument("src"); ap.add_argument("dst")
ap.add_argument("--ratio", type=float, required=True); ap.add_argument("--seed", type=int, default=0)
a = ap.parse_args()
src, dst = Path(a.src), Path(a.dst)
rows = (src / "train.jsonl").read_text().split("\n")[:-1]
meta = (src / "train.meta.jsonl").read_text().split("\n")[:-1]
assert len(rows) == len(meta)
by_review = collections.defaultdict(lambda: ([], []))
for i, (r, m) in enumerate(zip(rows, meta)):
    y = json.loads(r)["target"]["yes"]
    by_review[json.loads(m)["review_id"]][0 if y == 1.0 else 1].append(i)
rng, keep = random.Random(a.seed), set()
for rid in sorted(by_review):
    pos, neg = by_review[rid]
    keep |= set(pos) | set(rng.sample(neg, min(len(neg), round(a.ratio * len(pos)))))
dst.mkdir(parents=True, exist_ok=False)
idx = sorted(keep)
(dst / "train.jsonl").write_text("".join(rows[i] + "\n" for i in idx))
(dst / "train.meta.jsonl").write_text("".join(meta[i] + "\n" for i in idx))
n_pos = sum(json.loads(rows[i])["target"]["yes"] == 1.0 for i in idx)
info = dict(src=str(src), ratio=a.ratio, seed=a.seed, rows=len(idx), includes=n_pos, src_rows=len(rows))
(dst / "subsample.json").write_text(json.dumps(info, indent=1) + "\n")
print(info)
