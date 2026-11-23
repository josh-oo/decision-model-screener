"""Stage-2 adaptation set from CLEF TAR 2018 Task 2 *training* topics (42 Cochrane DTA reviews = the reliable 2017
topics). The 2018 test topics (30 DTA) are not read: they stay a held-out generalisation test.

  .venv/bin/python scripts/build_clef_dta_adapt.py [--neg-ratio 3] [--seed 0]

- Topics: 2018 Task2 Training topics that have Cochrane criteria in data/processed/cochrane_criteria.jsonl (others are
  left out and listed in config.json). Criteria: the review's "Criteria for considering studies" sections, rendered
  "<section>: <text>" one per line like the CLEF val criteria (DTA section names kept as Cochrane writes them).
- Labels: CLEF abstract-level qrels (binary). Rows: every include plus --neg-ratio sampled excludes per include, per
  review; records without an abstract are left out (as for all train data).
- Leakage guard: every paper (PMID) that is a record of a CLEF TAR 2019 val or test review is removed; no topic is a
  2019 val/test review or in the Cochrane train set (asserted).
- Output: data/processed/onejev/<base>__clefdta2018train/ with train.jsonl / train.meta.jsonl (OneJev slot rows) and
  the base val files (symlinks), so val is the usual 17 reviews.
Downloaded data (data/raw/clef_tar_repo, a sparse clone of github.com/CLEF-TAR/tar) is only read as text.
"""
import argparse, collections, json, os, random, re, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src")); sys.path.insert(0, str(ROOT / "scripts"))
from screening import fetch_pubmed  # noqa: E402
import slot_format as sf  # noqa: E402

T2 = ROOT / "data" / "raw" / "clef_tar_repo" / "2018-TAR" / "Task2"
O = ROOT / "data" / "processed" / "onejev"
ap = argparse.ArgumentParser()
ap.add_argument("--base", default="review-criteria__record-title+abstract__label-abstract_else_final__train-neg1"
                                   "__plus-cochrane-train_neg1__slot")
ap.add_argument("--neg-ratio", type=float, default=3.0)
ap.add_argument("--seed", type=int, default=0)
a = ap.parse_args()
dst = O / f"{a.base}__clefdta2018train"
dst.mkdir(parents=True, exist_ok=False)


def criteria_text(md: str) -> str:
    """'#### Section' blocks of the Cochrane criteria markdown -> 'Section: text' lines."""
    out, head, buf = [], None, []
    for line in md.splitlines():
        m = re.match(r"^#{2,6}\s*(.+?)\s*$", line)
        if m:
            if head and buf:
                out.append(f"{head}: " + "\n".join(buf).strip())
            head, buf = (None if m.group(1).lower().startswith("criteria for considering") else m.group(1)), []
        elif line.strip():
            buf.append(line.strip())
    if head and buf:
        out.append(f"{head}: " + "\n".join(buf).strip())
    return "\n".join(out) if out else md.strip()


topics = sorted(os.listdir(T2 / "Training" / "topics"))
assert not set(topics) & set(os.listdir(T2 / "Testing" / "topics"))
crit = {}
for line in open(ROOT / "data" / "processed" / "cochrane_criteria.jsonl"):
    r = json.loads(line)
    crit[r["review"]] = r
reviews19 = {json.loads(l)["review_id"]: json.loads(l)["source"] for l in open(ROOT / "data/processed/training/reviews.jsonl")}
cochrane_train = {json.loads(l)["review_id"] for l in open(ROOT / "data/processed/cochrane/train_neg1/reviews.jsonl")}
assert not set(topics) & {k for k, v in reviews19.items() if v == "tar2019"}, "topic is a 2019 val/test review"
assert not set(topics) & cochrane_train, "topic is in the Cochrane train set"
pmids19 = set()
for line in open(ROOT / "data/processed/training/records.jsonl"):
    r = json.loads(line)
    if reviews19.get(r["review_id"]) == "tar2019" and r.get("pmid"):
        pmids19.add(r["pmid"])

qrels = collections.defaultdict(dict)
for line in open(T2 / "Training" / "qrels" / "full.train.abs.2018.qrels"):
    t, _, p, y = line.split()
    qrels[t][p] = int(y)
use = [t for t in topics if t in crit and crit[t].get("criteria")]
rng = random.Random(a.seed)
picked, n_guard = [], 0
for t in use:
    items = qrels[t]
    clean = {p: y for p, y in items.items() if p not in pmids19}
    n_guard += len(items) - len(clean)
    pos = sorted(p for p, y in clean.items() if y)
    neg = sorted(p for p, y in clean.items() if not y)
    picked += [(t, p, 1) for p in pos] + [(t, p, 0) for p in rng.sample(neg, min(len(neg), round(a.neg_ratio * len(pos))))]
pub = fetch_pubmed(sorted({p for _, p, _ in picked}))
rows, n_noabs = [], 0
for t, p, y in picked:
    rec = pub.get(p) or {}
    if not (rec.get("abstract") or "").strip():
        n_noabs += 1
        continue
    rows.append((t, p, y))
rng.shuffle(rows)
ctext = {t: criteria_text(crit[t]["criteria"]) for t in use}
with open(dst / "train.jsonl", "w") as f, open(dst / "train.meta.jsonl", "w") as fm:
    for t, p, y in rows:
        rec = pub[p]
        f.write(json.dumps({"id": f"{t}|pmid:{p}", "source": "clefdta2018", "task": "screening",
                            "state": sf.state({"criteria": ctext[t]}),
                            "question": {"type": "noul", "instructions": sf.question({"title": rec["title"],
                                                                                      "abstract": rec["abstract"]})},
                            "target": {"yes": float(y), "no": 1.0 - y}}, ensure_ascii=False) + "\n")
        fm.write(json.dumps({"review_id": t, "record_id": f"pmid:{p}", "label_source": "abstract"}) + "\n")
for name in ["val.jsonl", "val.meta.jsonl"]:
    os.symlink(O / a.base / name, dst / name)
cfg = json.loads((O / a.base / "config.json").read_text())
cfg.update(derived_from=a.base, adaptation_set={
    "source": "CLEF TAR 2018 Task 2 Training topics (Cochrane DTA; = reliable 2017 topics), abstract-level qrels",
    "topics_used": use, "topics_without_criteria": sorted(set(topics) - set(use)),
    "neg_ratio": a.neg_ratio, "seed": a.seed, "rows": len(rows), "includes": sum(y for *_, y in rows),
    "papers_removed_by_2019_guard": n_guard, "sampled_without_abstract_left_out": n_noabs})
(dst / "config.json").write_text(json.dumps(cfg, indent=2) + "\n")
print(json.dumps(cfg["adaptation_set"] | {"topics_used": len(use)}, indent=1))
