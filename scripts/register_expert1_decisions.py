"""Expert assessment: decisions of the first expert (the pilot expert) and agreement with the second (2026-12-22).

The first expert judged the 40 records of runs/register_picojev/title_nofilter/expert1_assessment.csv that he had not
judged in the pilot; for the other 13 of the 53 records his pilot decision stands (NOTES 2026-12-14, point 5). Coding
as for expert 2 (NOTES 2026-12-17): a record is an abstract-level include when the expert includes it or cannot exclude
it from title and abstract (pilot "dubbio", sheet "maybe"). His sheet has no separate "full text needed" decision: most
of his includes carry "Check full text" in the note, so only the abstract-level label is comparable between experts.

Reads
  runs/register_picojev/title_nofilter/expert1_assessment_filled.csv        returned sheet (not committed: has abstracts)
  results/register_picojev/title_nofilter/expert2_decisions.csv         expert 2, ranks, pilot decisions
Writes
  results/register_picojev/title_nofilter/expert1_decisions.csv
  results/register_picojev/title_nofilter/agreement.json

  .venv/bin/python scripts/register_expert1_decisions.py
"""
import csv, json
import numpy as np
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RES = ROOT / "results/register_picojev/title_nofilter"
SHEET = ROOT / "runs/register_picojev/title_nofilter/expert1_assessment_filled.csv"
LISTS = {"PicoJev-0.8B": "rank_PicoJev-0.8B", "PicoJev-9B": "rank_PicoJev-9B"}
ABS_INCLUDE = {"include", "maybe", "dubbio", "fulltext_needed"}


def kappa(a, b):
    n = len(a)
    po = sum(x == y for x, y in zip(a, b)) / n
    pa, pb = sum(a) / n, sum(b) / n
    pe = pa * pb + (1 - pa) * (1 - pb)
    return po, (po - pe) / (1 - pe) if pe < 1 else float("nan")


def kappa_ci(a, b, n_boot=100_000, seed=0):  # percentile bootstrap over records
    a, b, rng = np.array(a), np.array(b), np.random.default_rng(seed)
    ks = []
    for _ in range(n_boot):
        i = rng.integers(0, len(a), len(a))
        ks.append(kappa(list(a[i]), list(b[i]))[1])
    return [round(float(x), 3) for x in np.nanpercentile(ks, [2.5, 97.5])]


def main():
    e2 = list(csv.DictReader(open(RES / "expert2_decisions.csv")))
    sheet = {r["pmid"]: r for r in csv.DictReader(open(SHEET, encoding="utf-8-sig"))}
    assert set(sheet) <= {r["pmid"] for r in e2} and len(sheet) == 40
    rows = []
    for r in e2:
        s = sheet.get(r["pmid"])
        if s:
            dec, note, src = s["decision"].strip().lower(), s["note"], "sheet"
        else:
            dec, note, src = r["pilot_decision"], "", "pilot"
        assert dec in {"include", "exclude", "maybe", "dubbio"}, (r["pmid"], dec)
        rows.append({"n": r["n"], "pmid": r["pmid"], "rank_PicoJev-0.8B": r["rank_PicoJev-0.8B"],
                     "rank_PicoJev-9B": r["rank_PicoJev-9B"], "decision": dec,
                     "abstract_level_include": int(dec in ABS_INCLUDE),
                     "check_full_text_in_note": int("check full text" in note.lower()),
                     "source": src, "note": note,
                     "expert2_decision": r["decision"], "expert2_abstract_level_include": r["abstract_level_include"],
                     "title": r["title"]})
    with open(RES / "expert1_decisions.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]), quoting=csv.QUOTE_ALL)
        w.writeheader(); w.writerows(rows)

    out = {}
    for name, sel in [("all_53", rows)] + [(m, [r for r in rows if r[c]]) for m, c in LISTS.items()]:
        a = [r["abstract_level_include"] for r in sel]
        b = [int(r["expert2_abstract_level_include"]) for r in sel]
        po, k = kappa(a, b)
        out[name] = {"n": len(sel), "expert1_abstract_include": sum(a), "expert2_abstract_include": sum(b),
                     "both_include": sum(x and y for x, y in zip(a, b)),
                     "both_exclude": sum(not x and not y for x, y in zip(a, b)),
                     "only_expert1": sum(x and not y for x, y in zip(a, b)),
                     "only_expert2": sum(y and not x for x, y in zip(a, b)),
                     "agreement": round(po, 3), "cohen_kappa": round(k, 3),
                     "cohen_kappa_ci95": kappa_ci(a, b)}
    out["expert1_decisions"] = {d: sum(r["decision"] == d for r in rows) for d in ("include", "maybe", "dubbio", "exclude")}
    out["expert1_includes_with_check_full_text"] = sum(r["decision"] == "include" and r["check_full_text_in_note"]
                                                       for r in rows)
    json.dump(out, open(RES / "agreement.json", "w"), indent=1)
    print(json.dumps(out, indent=1))
    for r in rows:
        if r["abstract_level_include"] != int(r["expert2_abstract_level_include"]):
            print(r["n"], r["pmid"], r["decision"], "vs", r["expert2_decision"], "|", r["note"][:90])


if __name__ == "__main__":
    main()
