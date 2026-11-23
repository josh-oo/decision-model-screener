"""Derived OneJev data set with distillation targets: yes = (1 - w) * label + w * teacher p (FINDINGS entry 15 recipe).

  python scripts/soft_targets_onejev.py --data <onejev data dir name> --scores <teacher train_scores .jsonl> \
      --name <suffix> --weight 0.5

Writes data/processed/onejev/<data>__<suffix>/ with train.jsonl (only "target" changed), train.meta.jsonl copied, and
val.jsonl / val.meta.jsonl as symlinks to the source (val is unchanged). The source directory is not touched.
"""
import argparse, json, os, shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ap = argparse.ArgumentParser()
ap.add_argument("--data", required=True)
ap.add_argument("--scores", required=True)
ap.add_argument("--name", required=True, help="suffix of the new data dir, e.g. kd-9b-w0.5")
ap.add_argument("--weight", type=float, default=0.5)
args = ap.parse_args()

src = ROOT / "data" / "processed" / "onejev" / args.data
dst = src.parent / f"{args.data}__{args.name}"
assert not dst.exists(), f"{dst} exists"
scores = [json.loads(l) for l in open(args.scores)]
meta = [json.loads(l) for l in open(src / "train.meta.jsonl")]
assert len(scores) == len(meta)

dst.mkdir()
w = args.weight
with open(src / "train.jsonl") as fin, open(dst / "train.jsonl", "w") as fout:
    for i, line in enumerate(fin):
        r = json.loads(line)
        s, m = scores[i], meta[i]
        assert s["row"] == i and (s["review_id"], s["record_id"]) == (m["review_id"], m["record_id"])
        assert s["label"] == r["target"]["yes"]
        y = (1 - w) * r["target"]["yes"] + w * s["p"]
        r["target"] = {"yes": y, "no": 1 - y}
        fout.write(json.dumps(r, ensure_ascii=False) + "\n")
shutil.copy(src / "train.meta.jsonl", dst / "train.meta.jsonl")
for f in ("val.jsonl", "val.meta.jsonl"):
    os.symlink(src / f, dst / f)
cfg = json.load(open(src / "config.json"))
cfg.update({"target": f"yes = {1 - w:g} * label + {w:g} * teacher p", "teacher_scores": str(args.scores),
            "source": args.data})
json.dump(cfg, open(dst / "config.json", "w"), indent=2)
print(f"wrote {dst}: {i + 1} train rows")
