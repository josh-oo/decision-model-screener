"""Texts of the top-N dense candidates of one review, from the local PubMed baseline XML (no network).

  .venv/bin/python scripts/expansion_dense_texts.py --review CD005139 --query hyde-opus --n 40000

Reads runs/expansion_dense/<query>__<review>.npz (scripts/expansion_dense.py search), finds each PMID's baseline file
via data/processed/pubmed_medcpt/*.npz, and parses title/abstract with screening.parse_pubmed_xml (the same format as
the E-utilities texts the models were scored on: "LABEL: text" lines for structured abstracts).
Output: data/processed/expansion_dense/<review>__<query>__top<n>.jsonl (pmid, dense_rank, dense_score, title, abstract).
"""
import argparse, glob, gzip, json, sys
from multiprocessing import Pool
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
from screening import parse_pubmed_xml  # noqa: E402

EMB = ROOT / "data" / "processed" / "pubmed_medcpt"
SRC = ROOT / "data" / "raw" / "pubmed_baseline"


def parse(job):
    name, wanted = job
    found = parse_pubmed_xml(gzip.open(SRC / name).read())
    return {p: found[p] for p in wanted}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--review", required=True)
    ap.add_argument("--query", default="hyde-opus")
    ap.add_argument("--n", type=int, default=40000)
    args = ap.parse_args()
    z = np.load(ROOT / "runs" / "expansion_dense" / f"{args.query}__{args.review}.npz")
    pmids, scores = z["pmid"][:args.n], z["score"][:args.n]
    want = set(int(p) for p in pmids)
    jobs = {}
    for f in sorted(glob.glob(str(EMB / "pubmed26n*.npz"))):
        hit = [str(p) for p in np.load(f)["pmid"] if int(p) in want]
        if hit:
            jobs[Path(f).name.replace(".npz", ".xml.gz")] = hit
    print(f"{len(pmids)} PMIDs in {len(jobs)} baseline files", flush=True)
    text = {}
    with Pool(16) as pool:
        for d in pool.imap_unordered(parse, jobs.items()):
            text.update(d)
    out = ROOT / "data" / "processed" / "expansion_dense" / f"{args.review}__{args.query}__top{args.n}.jsonl"
    out.parent.mkdir(parents=True, exist_ok=True)
    with open(out, "w") as f:
        for i, (p, s) in enumerate(zip(pmids, scores)):
            t = text[str(p)]
            f.write(json.dumps({"pmid": str(p), "dense_rank": i + 1, "dense_score": float(s),
                                "title": t["title"], "abstract": t["abstract"]}) + "\n")
    n_abs = sum(1 for p in pmids if text[str(p)]["abstract"])
    print(f"wrote {out} ({n_abs} with abstract, {len(pmids) - n_abs} title only)")


if __name__ == "__main__":
    main()
