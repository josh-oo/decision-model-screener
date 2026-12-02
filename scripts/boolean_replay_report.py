"""Failure modes of the Boolean searches for the Cochrane-listed dense candidates (appendix app:cochrane-lists), from
results/boolean_replay/missed.csv (scripts/boolean_replay.py).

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
import re
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "results/boolean_replay"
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
    "CD012164": {3: "population", 23: "design"},  # leg ulcer
    "CD012342": {70: "design"},
    "CD012455": {3: "design"},
    "CD012551": {8: "population", 23: "population", 32: "design"},  # chronic prostatitis / pelvic pain
}
NAMES = {"population": "Condition or population", "intervention": "Intervention", "design": "Study design filter",
         "exclusion": "Exclusion filter (NOT)"}
GROUPS = [("included", "Included"), ("excluded", "Excluded"), ("awaitingAssessmentStudies", "Awaiting"),
          ("ongoingStudies", "Ongoing")]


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
    cats = sorted({LABELS[r.review][int(b.split(":")[1])] for b in r.blocks.split(";")})
    modes.append(NAMES[cats[0]] if len(cats) == 1 else "Several blocks")
m["mode"] = modes
m.to_csv(OUT / "failure_modes.csv", index=False)

order = ["Condition or population", "Intervention", "Study design filter", "Several blocks", "Exclusion filter (NOT)",
         "Indexed after the search date", "Matched by the replayed query"]
t = pd.crosstab(m["mode"], m["group"]).reindex(index=order, columns=[g for g, _ in GROUPS], fill_value=0)
t.columns = [n for _, n in GROUPS]
t["Total"] = t.sum(axis=1)
t.loc["Total"] = t.sum()
t.to_csv(OUT / "failure_modes_table.csv")
print(t.to_string())
print("\nno abstract among the missed:", int((~m.has_abstract).sum()), "of", len(m),
      "| status:", m.status.value_counts().to_dict())
print("several blocks:", m[m["mode"] == "Several blocks"].blocks.value_counts().head(10).to_dict())
