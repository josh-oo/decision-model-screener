"""TREC Clinical Trials 2021/2022 rows: every judged (patient, trial) pair, for the decision-model-vs-reranker check
(paper/NOTES.md decision 2026-12-01; FINDINGS entry to come).

  python3 -I scripts/trec_ct_rows.py

Input (data/raw/trec_ct, fetched 2026-12-01): topics{2021,2022}.xml, qrels{2021,2022}.txt (trec.nist.gov/data/trials;
0 not relevant, 1 excluded, 2 eligible) and the corpus snapshot ClinicalTrials.2021-04-27.part{1..5}.zip
(www.trec-cds.org/2021_data; one XML file per trial; used by both years).

Framing as in screening: the trial is the "criteria" side, the patient the "record" side.
- Trial text (the same for every system): title, conditions, sex / age / healthy-volunteer fields and the eligibility
  criteria text block of the registry record, in that order.
- Decision models: one 3-option Choice question; state = the trial text; instructions = the patient description;
  option texts from the TREC CT 2021 assessor instructions (www.trec-cds.org/2021.html).
Writes data/trec_ct/{2021,2022}.jsonl (rows, OneJev format), {year}.meta.jsonl (topic, trial, label, trial_text,
patient) for the reranker scorer. Never drops a pair; a trial missing from the snapshot is an error.
--partial (speed pilot only, never for results): use the zips that are complete, keep only the pairs whose trial is
in them, and write to data/trec_ct_partial/.
"""
import json, re, sys, zipfile
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PARTIAL = "--partial" in sys.argv
RAW, OUT = ROOT / "data/raw/trec_ct", ROOT / ("data/trec_ct_partial" if PARTIAL else "data/trec_ct")
LABELS = {"0": "not relevant", "1": "excluded", "2": "eligible"}
OPTIONS = {"eligible": "The patient meets the inclusion criteria and the exclusion criteria do not apply.",
           "excluded": "The patient meets the inclusion criteria, but is excluded on the grounds of the trial's "
                       "exclusion criteria.",
           "not relevant": "The patient does not meet the inclusion criteria, or the description does not give "
                           "sufficient information to qualify for the trial."}
INSTRUCTIONS = "Patient:\n{patient}\n\nWhich of the options describes this patient for this clinical trial?"


def topics(year):
    root = ET.parse(RAW / f"topics{year}.xml").getroot()
    return {t.get("number"): re.sub(r"\s+", " ", t.text or "").strip() for t in root.iter("topic")}


def qrels(year):
    with open(RAW / f"qrels{year}.txt") as f:
        return [(q, d, LABELS[r]) for q, _, d, r in (l.split() for l in f if l.strip())]


def text(el, path):
    x = el.find(path)
    return re.sub(r"[ \t]+", " ", x.text or "").strip() if x is not None and x.text else ""


def trial_text(xml_bytes):
    s = ET.fromstring(xml_bytes)
    crit = text(s, "eligibility/criteria/textblock")
    crit = "\n".join(l.strip() for l in crit.splitlines() if l.strip())
    parts = [f"Title: {text(s, 'official_title') or text(s, 'brief_title')}",
             "Conditions: " + "; ".join(c.text.strip() for c in s.findall("condition") if c.text),
             f"Sex: {text(s, 'eligibility/gender') or 'not stated'}",
             f"Minimum age: {text(s, 'eligibility/minimum_age') or 'not stated'}",
             f"Maximum age: {text(s, 'eligibility/maximum_age') or 'not stated'}",
             f"Accepts healthy volunteers: {text(s, 'eligibility/healthy_volunteers') or 'not stated'}",
             f"Eligibility criteria:\n{crit or 'not stated'}"]
    return "\n".join(parts)


pairs = {y: qrels(y) for y in (2021, 2022)}
need = {d for y in pairs for _, d, _ in pairs[y]}
trials = {}
for zp in sorted((RAW / "corpus").glob("ClinicalTrials.2021-04-27.part*.zip")):
    if PARTIAL and not zipfile.is_zipfile(zp):
        continue
    with zipfile.ZipFile(zp) as z:
        for name in z.namelist():
            nct = Path(name).stem
            if name.endswith(".xml") and nct in need:
                trials[nct] = trial_text(z.read(name))
missing = need - trials.keys()
if PARTIAL:
    pairs = {y: [x for x in ps if x[1] in trials] for y, ps in pairs.items()}
assert PARTIAL or not missing, f"{len(missing)} judged trials not in the snapshot, e.g. {sorted(missing)[:5]}"

OUT.mkdir(parents=True, exist_ok=True)
for year, ps in pairs.items():
    pt = topics(year)
    with open(OUT / f"{year}.jsonl", "w") as fr, open(OUT / f"{year}.meta.jsonl", "w") as fm:
        for q, d, lab in ps:
            row = {"id": f"{year}|{q}|{d}", "source": "trec_ct", "task": "trial_matching",
                   "state": {"trial": trials[d]},
                   "question": {"type": "choice", "instructions": INSTRUCTIONS.format(patient=pt[q]),
                                "criteria": OPTIONS},
                   "target": {lab: 1.0}}
            fr.write(json.dumps(row, ensure_ascii=False) + "\n")
            fm.write(json.dumps({"topic": q, "trial": d, "label": lab, "trial_text": trials[d], "patient": pt[q]},
                                ensure_ascii=False) + "\n")
    print(year, len(ps), "pairs,", len({q for q, _, _ in ps}), "topics")
