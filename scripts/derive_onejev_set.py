"""Derived OneJev request set: change how the Cochrane rows enter training, keep everything else.

Cochrane labels are final (post-full-text) decisions and its negatives are PubMed similar articles, i.e. near-misses.
Training on them pushes records that pass abstract screening but fail on full text far down (FINDINGS entry 19).
Two levers, one per derived set:
  --cochrane-neg-target T   Cochrane negatives get the soft target yes=T instead of 0 (SYNERGY+ rows unchanged)
  --cochrane-frac F         keep the Cochrane rows of a random fraction F of the Cochrane reviews (whole reviews)
Val files are symlinked, so val records stay identical.

  .venv/bin/python scripts/derive_onejev_set.py --src <dir name> --dst <dir name> --cochrane-neg-target 0.2
"""
import argparse, json, os, random
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
O = ROOT / "data" / "processed" / "onejev"
ap = argparse.ArgumentParser()
ap.add_argument("--src", required=True)
ap.add_argument("--dst", required=True)
ap.add_argument("--cochrane-neg-target", type=float, default=0.0)
ap.add_argument("--cochrane-frac", type=float, default=1.0)
ap.add_argument("--seed", type=int, default=0)
a = ap.parse_args()
src, dst = O / a.src, O / a.dst
dst.mkdir(parents=True, exist_ok=False)

meta = [json.loads(l) for l in open(src / "train.meta.jsonl")]
cochrane_reviews = sorted({m["review_id"] for m in meta if m["label_source"] == "cochrane"})
keep_reviews = set(random.Random(a.seed).sample(cochrane_reviews, round(a.cochrane_frac * len(cochrane_reviews))))

n = {"kept": 0, "dropped": 0, "softened": 0}
with open(src / "train.jsonl") as fi, open(dst / "train.jsonl", "w") as fo, open(dst / "train.meta.jsonl", "w") as fm:
    for line, m in zip(fi, meta):
        if m["label_source"] == "cochrane":
            if m["review_id"] not in keep_reviews:
                n["dropped"] += 1
                continue
            if a.cochrane_neg_target:
                r = json.loads(line)
                assert r["source"] == "cochrane" and r["id"] == f'{m["review_id"]}|{m["record_id"]}'
                if r["target"] == {"yes": 0.0, "no": 1.0}:
                    r["target"] = {"yes": a.cochrane_neg_target, "no": 1.0 - a.cochrane_neg_target}
                    line = json.dumps(r, ensure_ascii=False) + "\n"
                    n["softened"] += 1
        fo.write(line); fm.write(json.dumps(m) + "\n"); n["kept"] += 1

for f in ["val.jsonl", "val.meta.jsonl"]:
    os.symlink(src / f, dst / f)
cfg = json.loads((src / "config.json").read_text())
cfg["derived_from"] = a.src
cfg["cochrane_neg_target"] = a.cochrane_neg_target
cfg["cochrane_frac"] = a.cochrane_frac
cfg["cochrane_reviews_kept"] = f"{len(keep_reviews)}/{len(cochrane_reviews)}"
cfg["target"] = f"yes = label; Cochrane negatives yes = {a.cochrane_neg_target}" if a.cochrane_neg_target else cfg["target"]
(dst / "config.json").write_text(json.dumps(cfg, indent=2) + "\n")
print(a.dst, n, cfg["cochrane_reviews_kept"])
