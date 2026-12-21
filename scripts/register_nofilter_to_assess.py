"""Expert lists of the register check WITHOUT the trial-word filter (user, 2026-12-17). Everything else as
scripts/register_title.py (FINDINGS 86): candidates = top 50,000 of the one-sentence query, score >= 0.5, not linked to
a register report, highest score first, 30 per model. The filter (title or abstract matches register_picojev.TRIAL)
came from the pilot and is dropped: the lists are the models' own top 30. No new scoring.

Writes
  results/register_picojev/title_nofilter/top30_PicoJev-{0.8B,9B}.csv   the lists (trial_words, rank in the filtered list)
  results/register_picojev/title_nofilter/lists_for_experts.csv         one row per record: ranks, scores, whether it
                                                                        is in the filtered lists, pilot decision
  results/register_picojev/title_nofilter/summary.json
  runs/register_picojev/title_nofilter/expert2_assessment.{csv,xlsx}    all records, format of register_to_assess.py
                                                                        without decision_after_full_text
  runs/register_picojev/title_nofilter/expert1_assessment.{csv,xlsx}    the records the first expert did not judge in
                                                                        the pilot
The PicoJev-0.8B list comes first in the experts' files. The files with abstracts are not committed (runs/).

  .venv/bin/python scripts/register_nofilter_to_assess.py
"""
import collections, csv, glob, json, sys
from multiprocessing import Pool
from pathlib import Path

import numpy as np
from openpyxl import Workbook
from openpyxl.styles import Alignment, Font

sys.path.insert(0, str(Path(__file__).resolve().parent))
import register_title as rt  # noqa: E402
import register_to_assess as ra  # noqa: E402
from register_title import K, MODELS, N_LIST, RUNS, SPLIT, TRIAL, rp, xd  # noqa: E402

OUT = ra.OUT / "title_nofilter"
LISTS = ra.LISTS / "title_nofilter"
HEAD = ["n", "decision", "note", "study_already_in_register", "title", "abstract", "year", "journal", "authors",
        "pmid", "doi", "pubmed_link"]      # no decision_after_full_text column (user, 2026-12-17)
WIDTH = {"n": 5, "decision": 12, "note": 30, "study_already_in_register": 16,
         "title": 60, "abstract": 90, "journal": 25, "authors": 30, "pubmed_link": 40}


def write_expert(name, rows):
    with open(LISTS / f"{name}.csv", "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(HEAD)
        w.writerows(rows)
    wb = Workbook()
    ws = wb.active
    ws.title = "to_assess"
    ws.append(HEAD)
    for r in rows:
        ws.append(r)
    for i, h in enumerate(HEAD):
        col = ws.cell(1, i + 1).column_letter
        ws.column_dimensions[col].width = WIDTH.get(h, 12)
        for c in ws[col]:
            c.alignment = Alignment(wrap_text=True, vertical="top")
    for c in ws[1]:
        c.font = Font(bold=True)
    ws.freeze_panes = "A2"
    for row in ws.iter_rows(min_row=2):
        row[-1].hyperlink = row[-1].value
    wb.save(LISTS / f"{name}.xlsx")


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    LISTS.mkdir(parents=True, exist_ok=True)
    how, _, _ = rp.register_links()
    t, _ = rt.pools()
    trank = {p: i + 1 for i, p in enumerate(t)}
    pool = t[:K]
    text = json.loads((rp.RUNOUT / "texts.json").read_text())
    text.update(json.loads((rt.RUNOUT / "texts.json").read_text()))
    judged = {r["pmid"]: r["decision"] for r in csv.DictReader(open(ra.OUT / "pilot30_decisions.csv"))}

    def words(q):
        return bool(TRIAL.search(text[q]["title"] + " " + (text[q]["abstract"] or "")))

    info, filt, out = {}, {}, {}
    for name, run in MODELS.items():
        p = {}
        for tag in (rp.TAG, rt.TAG):
            for l in open(RUNS / run / f"vllm{tag}" / f"{SPLIT}_scores.jsonl"):
                r = json.loads(l)
                p[r["record_id"][5:]] = r["p"]
        kept = sorted((q for q in pool if p[q] >= 0.5), key=lambda q: (-p[q], trank[q]))
        miss = [q for q in kept if q not in how]
        new = miss[:N_LIST]
        filt[name] = [r["pmid"] for r in csv.DictReader(open(rt.OUT / f"top{N_LIST}_{name}.csv"))]
        assert filt[name] == [q for q in miss if words(q)][:N_LIST]
        d = collections.Counter(judged[q] for q in new if q in judged)
        out[name] = {"kept_p>=0.5": len(kept), "kept_linked": len(kept) - len(miss), "kept_not_linked": len(miss),
                     "list_p_min": round(p[new[-1]], 4), "list_with_trial_words": sum(map(words, new)),
                     "same_as_filtered_list": len(set(new) & set(filt[name])),
                     "left": [q for q in filt[name] if q not in new], "entered": [q for q in new if q not in filt[name]],
                     "pilot_decisions_in_list": dict(sorted(d.items()))}
        with open(OUT / f"top{N_LIST}_{name}.csv", "w", newline="") as f:
            w = csv.writer(f)
            w.writerow(["rank", "pmid", "p", "title_dense_rank", "trial_words", "rank_in_filtered_list", "title"])
            for i, q in enumerate(new, 1):
                info.setdefault(q, {})[name] = (i, round(p[q], 4))
                w.writerow([i, q, round(p[q], 4), trank[q], int(words(q)),
                            filt[name].index(q) + 1 if q in filt[name] else "", text[q]["title"]])

    order = sorted(info, key=lambda q: (min(r for r, _ in info[q].values()), int(q)))
    order = [q for q in order if ra.FIRST in info[q]] + [q for q in order if ra.FIRST not in info[q]]
    filtered = set().union(*map(set, filt.values()))
    with open(OUT / "lists_for_experts.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["pmid"] + [x for m in MODELS for x in (f"rank_{m}", f"p_{m}")]
                   + ["trial_words", "in_filtered_lists", "pilot_decision"])
        for q in order:
            w.writerow([q] + [x for m in MODELS for x in info[q].get(m, ("", ""))]
                       + [int(words(q)), int(q in filtered), judged.get(q, "")])

    jobs = []
    for f in sorted(glob.glob(str(xd.EMB / "pubmed26n*.npz"))):
        hit = {str(p) for p in np.load(f)["pmid"] if str(p) in set(order)}
        if hit:
            jobs.append((Path(f).name.replace(".npz", ".xml.gz"), hit))
    meta = {}
    with Pool(16) as pl:
        for d in pl.imap_unordered(ra.parse, jobs):
            meta.update(d)
    assert set(order) == set(meta)
    for q in order:                              # the title the models scored is the one the experts read
        assert meta[q]["title"] == text[q]["title"], q
    for name, pmids in (("expert2_assessment", order), ("expert1_assessment", [q for q in order if q not in judged])):
        rows = [[i, "", "", "", meta[q]["title"], meta[q]["abstract"] or "(no abstract in PubMed)", meta[q]["year"],
                 meta[q]["journal"], meta[q]["authors"], q, meta[q]["doi"], f"https://pubmed.ncbi.nlm.nih.gov/{q}/"]
                for i, q in enumerate(pmids, 1)]
        write_expert(name, rows)
        k = sum(ra.FIRST in info[q] for q in pmids)
        out[name] = {"records": len(pmids), f"rows_of_the_{ra.FIRST}_list": k,
                     "without_abstract": sum(not meta[q]["abstract"] for q in pmids)}
    d = collections.Counter(judged[q] for q in order if q in judged)
    a, b = (set(q for q in info if m in info[q]) for m in MODELS)
    out["union"] = {"records": len(order), "shared": len(a & b), "with_trial_words": sum(map(words, order)),
                    "in_filtered_lists": len(set(order) & filtered), "new": len(set(order) - filtered),
                    "filtered_records_no_longer_listed": len(filtered - set(order)),
                    "judged_in_pilot": sum(d.values()), "pilot_decisions": dict(sorted(d.items()))}
    (OUT / "summary.json").write_text(json.dumps(out, indent=2))
    print(json.dumps(out, indent=2))


if __name__ == "__main__":
    main()
