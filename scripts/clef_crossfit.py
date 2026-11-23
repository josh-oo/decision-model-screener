"""Cross-fitted adaptation on the CLEF TAR val reviews (stage 2 after Cochrane/SYNERGY+ training).

The val reviews are split into K folds by review. For fold k the model is adapted on the abstract-level labels of the
reviews in the other folds and scores only the reviews of fold k, so no review's labels influence its own scores
(zero-shot per review). The held-out scores of all folds together cover every val record once and are scored with the
usual metrics. CLEF test reviews are not touched.

  build:   .venv/bin/python scripts/clef_crossfit.py build --src <onejev data dir> --k 3 --neg-ratio 3
           writes data/processed/onejev/<src>__clef-cf<K>-f<k>/ with train.jsonl (adaptation rows of the other folds)
           and val.jsonl (all records of fold k), plus folds.json
  combine: .venv/bin/python scripts/clef_crossfit.py combine --runs <run name with {k}> --k 3 --step <final step>
           merges the held-out val_scores of the K fold runs and prints metrics at both label levels
"""
import argparse, collections, json, random, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
O = ROOT / "data" / "processed" / "onejev"
ap = argparse.ArgumentParser()
ap.add_argument("cmd", choices=["build", "combine"])
ap.add_argument("--src", default="review-criteria__record-title+abstract__label-abstract_else_final__train-neg1"
                                  "__plus-cochrane-train_neg1__slot")
ap.add_argument("--k", type=int, default=3)
ap.add_argument("--neg-ratio", type=float, default=3.0, help="sampled negatives per include, per review")
ap.add_argument("--seed", type=int, default=0)
ap.add_argument("--borderline-target", type=float, default=None,
                help="build: target for abstract includes that are final excludes (default: keep 1.0); the dir name "
                     "gets __tl<value>. Sampling is unchanged, so only these targets differ")
ap.add_argument("--runs", help="combine: run name pattern containing {k}")
ap.add_argument("--step", type=int, help="combine: step of the fold runs' final scores (or -1 for the last file)")
ap.add_argument("--base-step", action="store_true", help="combine: use the step-0 (before adaptation) scores")
a = ap.parse_args()

if a.cmd == "build":
    src = O / a.src
    rows = [l for l in open(src / "val.jsonl")]
    meta = [json.loads(l) for l in open(src / "val.meta.jsonl")]
    pos = collections.Counter()
    for l, m in zip(rows, meta):
        r = json.loads(l)
        assert m["label_source"] == "abstract" and r["id"] == f'{m["review_id"]}|{m["record_id"]}'
        pos[m["review_id"]] += r["target"]["yes"] == 1.0
    # greedy balance of includes over folds (largest review first), ties by review id
    folds = [[] for _ in range(a.k)]
    for rid in sorted(pos, key=lambda x: (-pos[x], x)):
        min(folds, key=lambda f: (sum(pos[x] for x in f), len(f))).append(rid)
    (O / f"{a.src}__clef-cf{a.k}.folds.json").write_text(json.dumps(
        [{"reviews": f, "includes": sum(pos[x] for x in f)} for f in folds], indent=1) + "\n")
    rng = random.Random(a.seed)
    by_review = collections.defaultdict(list)
    for l, m in zip(rows, meta):
        by_review[m["review_id"]].append((l, m))
    final = {}
    if a.borderline_target is not None:
        need = {(m["review_id"], m["record_id"]) for m in meta}
        for line in open(ROOT / "data" / "processed" / "training" / "records.jsonl"):
            r = json.loads(line)
            if (r["review_id"], r["record_id"]) in need:
                final[r["review_id"], r["record_id"]] = r["label_final"]
        assert len(final) == len(need)
    tl = "" if a.borderline_target is None else f"__tl{a.borderline_target:g}"

    def relabel(l, m):
        if a.borderline_target is None:
            return l
        r = json.loads(l)
        if r["target"]["yes"] == 1.0 and final[m["review_id"], m["record_id"]] == 0:
            r["target"] = {"yes": a.borderline_target, "no": 1.0 - a.borderline_target}
            return json.dumps(r, ensure_ascii=False) + "\n"
        return l

    for k, held in enumerate(folds):
        dst = O / f"{a.src}__clef-cf{a.k}-f{k}{tl}"
        dst.mkdir(parents=True, exist_ok=False)
        train = []
        for rid in sorted(by_review):
            if rid in held:
                continue
            items = by_review[rid]
            p = [x for x in items if json.loads(x[0])["target"]["yes"] == 1.0]
            n = [x for x in items if json.loads(x[0])["target"]["yes"] == 0.0]
            train += p + rng.sample(n, min(len(n), round(a.neg_ratio * len(p))))
        rng.shuffle(train)
        with open(dst / "train.jsonl", "w") as f, open(dst / "train.meta.jsonl", "w") as fm:
            for l, m in train:
                f.write(relabel(l, m)); fm.write(json.dumps(m) + "\n")
        with open(dst / "val.jsonl", "w") as f, open(dst / "val.meta.jsonl", "w") as fm:
            for l, m in zip(rows, meta):
                if m["review_id"] in held:
                    f.write(l); fm.write(json.dumps(m) + "\n")
        cfg = json.loads((src / "config.json").read_text())
        cfg.update(derived_from=a.src, clef_crossfit={"k": a.k, "fold": k, "held_out": held,
                   "train_reviews": sorted(set(by_review) - set(held)), "neg_ratio": a.neg_ratio, "seed": a.seed,
                   "train_labels": "CLEF TAR abstract-level" if a.borderline_target is None else
                   f"CLEF TAR three-level: final include 1, abstract include + final exclude {a.borderline_target:g}, "
                   "abstract exclude 0"})
        (dst / "config.json").write_text(json.dumps(cfg, indent=2) + "\n")
        print(f"fold {k}: held out {len(held)} reviews ({sum(pos[x] for x in held)} includes); "
              f"train {len(train)} rows ({sum(1 for l, _ in train if json.loads(l)['target']['yes'] == 1.0)} includes)")
else:
    import numpy as np
    def ap_(y, p):
        o = np.lexsort((rid_, -p)); y = y[o]; h = np.cumsum(y)
        return (h[y == 1] / (np.flatnonzero(y) + 1)).mean()
    def wss_(y, p):
        o = np.lexsort((rid_, -p)); y = y[o]; k = np.searchsorted(np.cumsum(y), np.ceil(0.95 * y.sum())) + 1
        return (len(y) - k) / len(y) - 0.05, ((y[k:] == 0).sum()) / (y == 0).sum()
    recs = []
    for k in range(a.k):
        d = ROOT / "runs" / a.runs.format(k=k) / "val_scores"
        files = sorted(d.glob("step-*.jsonl"))
        f = files[0] if a.base_step else (files[-1] if a.step in (None, -1) else d / f"step-{a.step:06d}.jsonl")
        recs += [json.loads(l) for l in open(f)]
    assert len(recs) == len({(r["review_id"], r["record_id"]) for r in recs}), "a record is scored twice"
    print(f"{len(recs)} records, {len({r['review_id'] for r in recs})} reviews")
    R = collections.defaultdict(list)
    for r in recs:
        R[r["review_id"]].append(r)
    out = {}
    for lab in ["abstract", "final"]:
        A, W, T = [], [], []
        for rs in R.values():
            y = np.array([r[f"label_{lab}"] for r in rs]); p = np.array([r["p"] for r in rs])
            rid_ = np.array([r["record_id"] for r in rs])  # ties broken by record id, as score_onejev
            if y.sum():
                A.append(ap_(y, p)); w, t = wss_(y, p); W.append(w); T.append(t)
        out[lab] = (100 * np.mean(A), 100 * np.mean(W), 100 * np.mean(T), len(A))
    print("MAP abs | MAP final | WSS@95 abs | WSS@95 final | TNR@95 abs | TNR@95 final")
    print(f'{out["abstract"][0]:.2f} | {out["final"][0]:.2f} | {out["abstract"][1]:.2f} | {out["final"][1]:.2f} | '
          f'{out["abstract"][2]:.2f} | {out["final"][2]:.2f}  (reviews {out["abstract"][3]}/{out["final"][3]})')
