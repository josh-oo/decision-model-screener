"""Files for the two experts after the switch of the expert assessment to the one-sentence query (user 2026-12-16;
lists of FINDINGS 86, results/register_picojev/title/top30_PicoJev-{0.8B,9B}.csv, union 54). The experts already have
the 50 records of the lists from the earlier pool (scripts/register_to_assess.py, FINDINGS 74); 38 of them are in the
new lists. This writes what is still missing, in the format of scripts/register_to_assess.py (no ranks, no scores):

  runs/register_picojev/title/expert2_additional.csv   the records of the new lists that are not among the 50
  runs/register_picojev/title/expert1_additional.csv   the same without the records the first expert judged in the pilot
  results/register_picojev/title/lists_for_experts.csv one row per record of the new lists: lists, ranks, whether the
                                                       experts have it already, the first expert's pilot decision
  results/register_picojev/title/no_longer_listed.csv  the records of the 50 that are in neither new list

  .venv/bin/python scripts/register_title_to_assess.py
"""
import csv, glob, sys
from multiprocessing import Pool
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "src"), str(ROOT / "scripts")]
import expansion_dense as xd  # noqa: E402
import register_to_assess as ra  # noqa: E402

OUT = ra.OUT / "title"
LISTS = ra.LISTS / "title"
LISTS.mkdir(parents=True, exist_ok=True)


def main():
    lists = {m: list(csv.DictReader(open(OUT / f"top30_{m}.csv"))) for m in ra.MODELS}
    old = {r["pmid"] for m in ra.MODELS for r in csv.DictReader(open(ra.OUT / f"top30_{m}.csv"))}
    judged = {r["pmid"]: r for r in csv.DictReader(open(ra.OUT / "pilot30_decisions.csv"))}
    info = {}
    for m, rows in lists.items():
        for r in rows:
            info.setdefault(r["pmid"], {})[m] = (int(r["rank"]), float(r["p"]))
    order = sorted(info, key=lambda q: (min(r for r, _ in info[q].values()), int(q)))
    order = [q for q in order if ra.FIRST in info[q]] + [q for q in order if ra.FIRST not in info[q]]
    add = [q for q in order if q not in old]
    jobs = []
    for f in sorted(glob.glob(str(xd.EMB / "pubmed26n*.npz"))):
        hit = {str(p) for p in np.load(f)["pmid"] if str(p) in set(add)}
        if hit:
            jobs.append((Path(f).name.replace(".npz", ".xml.gz"), hit))
    meta = {}
    with Pool(16) as pool:
        for d in pool.imap_unordered(ra.parse, jobs):
            meta.update(d)
    assert set(add) == set(meta)
    for name, pmids in (("expert2_additional", add), ("expert1_additional", [q for q in add if q not in judged])):
        with open(LISTS / f"{name}.csv", "w", newline="", encoding="utf-8-sig") as f:
            w = csv.writer(f)
            w.writerow(["n", "decision", "note", "decision_after_full_text", "study_already_in_register", "title",
                        "abstract", "year", "journal", "authors", "pmid", "doi", "pubmed_link"])
            for i, q in enumerate(pmids, 1):
                x = meta[q]
                w.writerow([i, "", "", "", "", x["title"], x["abstract"] or "(no abstract in PubMed)", x["year"],
                            x["journal"], x["authors"], q, x["doi"], f"https://pubmed.ncbi.nlm.nih.gov/{q}/"])
        k = sum(ra.FIRST in info[q] for q in pmids)
        print(f"{name}: {len(pmids)} records, rows 1-{k} in the {ra.FIRST} list")
    with open(OUT / "lists_for_experts.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["pmid"] + [x for m in ra.MODELS for x in (f"rank_{m}", f"p_{m}")] + ["among_the_50", "pilot_decision"])
        for q in order:
            w.writerow([q] + [x for m in ra.MODELS for x in info[q].get(m, ("", ""))]
                       + [int(q in old), judged[q]["decision"] if q in judged else ""])
    with open(OUT / "no_longer_listed.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["pmid", "pilot_decision"])
        for q in sorted(old - set(order), key=int):
            w.writerow([q, judged[q]["decision"] if q in judged else ""])
    pj = [judged[q]["decision"] for q in order if q in judged]
    print(f"new lists: {len(order)} records, {len(set(order) & old)} among the 50, {len(add)} additional "
          f"({sum(q in judged for q in add)} judged in the pilot); of the 50 no longer listed: {len(old - set(order))}; "
          f"judged in the pilot among the {len(order)}: {len(pj)} {({k: pj.count(k) for k in sorted(set(pj))})}")
    for m in ra.MODELS:
        print(m, "list: additional", sum(q not in old for q in info if m in info[q]),
              "judged in the pilot", sum(q in judged for q in info if m in info[q]))


if __name__ == "__main__":
    main()
