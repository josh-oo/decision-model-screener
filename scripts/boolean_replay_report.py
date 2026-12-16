"""Failure modes of the Boolean searches for the Subtask 1 includes among the dense candidates outside the Boolean
search (appendix app:cochrane-lists), from results/boolean_replay/missed.csv (scripts/boolean_replay.py). Counts by
label level (content-level include or abstract-level only) instead of the reference-list section since 2026-12-14;
the reference-list version is in results/boolean_replay/reference_lists/.

  .venv/bin/python scripts/boolean_replay_report.py

Each missed record gets one failure mode:
- matched today, but completed for MEDLINE (DateCompleted) after the end of the query's entry-date limit: "indexed
  after the search date". The CLEF sets hold no record completed after that date (checked on CD012069, CD010558,
  CD009642, CD011768: 0 of 17,376), so the searched database held only records indexed by then;
- matched today otherwise: "matched by the replayed query" (MeSH or Ovid/PubMed differences since the search, CLEF-set
  construction, or the replay's approximations, e.g. proximity with a wildcard replaced by AND);
- not matched: the concept blocks of the query that reject it (labels below, read off each query by hand), as
  "condition/population", "intervention", "study design", or "several blocks" when it fails more than one.
Outputs: results/boolean_replay/failure_modes.csv (per record) and failure_modes_table.csv (counts per list).
"""
import os
import re
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "results/boolean_replay" / ("title" if os.environ.get("DENSE_POOL") == "title" else "")  # as boolean_replay.py
TOPICS = ROOT / "data/raw/tar2019/test/topics"

# block line -> concept, read off each query (line numbers count non-empty query lines)
LABELS = {
    "CD001261": {10: "design"},
    "CD004414": {12: "population", 20: "design"},
    "CD006468": {13: "intervention", 16: "population"},  # anticoagulants; cancer
    "CD007867": {7: "population", 21: "design"},  # critical illness
    "CD009069": {22: "design"},
    "CD009642": {2: "population", 3: "design"},  # postoperative pain / care
    "CD010038": {6: "population", 50: "design"},  # vaccination (topic of the review)
    "CD010239": {2: "intervention", 6: "population", 8: "design"},  # resuscitation; preterm; humans and clinical trial
    "CD010558": {7: "population", 15: "design", 32: "exclusion"},  # treatment-resistant depression; NOT pub types/animals
    "CD010753": {9: "population"},  # insomnia
    "CD011571": {1: "population", 10: "intervention", 18: "design"},  # psoriasis; streptococcal
    "CD011768": {11: "population", 12: "intervention", 13: "design"},  # infant feeding; education
    "CD011977": {8: "design", 49: "intervention"},  # blue-light filtering
    "CD012069": {15: "population", 53: "design", 96: "intervention", 102: "population"},  # ADHD; methylphenidate; children
    "CD012164": {3: "population", 14: "intervention", 23: "design"},  # leg ulcer; endoscopic / vascular surgery
    "CD012342": {70: "design"},
    "CD012455": {3: "design"},
    "CD012551": {4: "population", 8: "population", 23: "population", 32: "design"},  # chronic prostatitis / pelvic pain
}
NAMES = {"population": "Condition or population", "intervention": "Intervention", "design": "Study design filter",
         "exclusion": "Exclusion filter (NOT)"}
GROUPS = [(True, "Content-level include"), (False, "Abstract-level only")]


def end_date(rid):
    q = (TOPICS / rid).read_text()
    m = re.search(r'ed\s*=\s*"\d{8}-(\d{8})"', q)
    return f"{m[1][:4]}/{m[1][4:6]}/{m[1][6:]}"


m = pd.read_csv(OUT / "missed.csv", dtype={"pmid": str})
modes = []
for r in m.itertuples():
    if r.matched_now:
        late = isinstance(r.completed, str) and r.completed > end_date(r.review)
        modes.append("Indexed after the search date" if late else "Matched by the replayed query")
        continue
    # "date:N" = the entry-date limit also rejects it; counted only if no concept block does (none so far)
    tags = r.blocks.split(";")
    blocks = [b for b in tags if not b.startswith("date:")]
    if not blocks:
        modes.append("Entry-date limit")
        continue
    lines = [int(b.split(":")[1]) for b in blocks]
    missing = [ln for ln in lines if ln not in LABELS.get(r.review, {})]
    if missing:
        raise SystemExit(f"label query lines {missing} of {r.review} in LABELS (PMID {r.pmid})")
    cats = sorted({LABELS[r.review][ln] for ln in lines})
    modes.append(NAMES[cats[0]] if len(cats) == 1 else "Several blocks")
m["mode"] = modes
m.to_csv(OUT / "failure_modes.csv", index=False)

order = ["Condition or population", "Intervention", "Study design filter", "Several blocks", "Exclusion filter (NOT)", "Entry-date limit",
         "Indexed after the search date", "Matched by the replayed query"]
t = pd.crosstab(m["mode"], m["content_include"]).reindex(index=order, columns=[g for g, _ in GROUPS], fill_value=0)
t.columns = [n for _, n in GROUPS]
t["Total"] = t.sum(axis=1)
t.loc["Total"] = t.sum()
t.to_csv(OUT / "failure_modes_table.csv")
print(t.to_string())
print("\nno abstract among the missed:", int((~m.has_abstract).sum()), "of", len(m),
      "| status:", m.status.value_counts().to_dict())
print("also on the reference lists:", int(m.listed.sum()), "of", len(m))
print("several blocks:", m[m["mode"] == "Several blocks"].blocks.value_counts().head(10).to_dict())
