"""Diagnostic for the title ablation (user, 2026-12-01): does the review title help because it spells out what the
criteria hide behind abbreviations? Score-only (no training), val only.

Writes two copies of data/release/rows/benchmark/val{,.meta}.jsonl; same rows, records, labels, order; only
state.review.criteria changes:
  data/release_abbrev/   every abbreviation that the criteria use without defining it is written out at its first
                         occurrence as "expansion (ABBR)" (Cochrane style). Later occurrences stay as they are.
  data/release_titletext/ "Review title: <title>\n" + criteria (title as text inside the criteria field, so the
                         criteria-only models see it without a new state key).

The dictionary is HAND-WRITTEN by Claude for the 17 val reviews (user's choice, 2026-12-01), after the per-review
title gains of seed 1 had been seen, so it is a diagnostic, not a method. Rule, fixed before scoring: every
abbreviation not defined in brackets inside the criteria is expanded, except citations/names (APA 2000, WHO 2018,
GOLD 2017, ECLIPSE study), brand names (EYLEA) and Roman numerals (Class II). Defined forms (e.g. "(CPP-ACP)", BCVA)
are left alone.

  python3 scripts/expand_abbrev.py
  then: SCREENER_DATA=data/release_abbrev score_vllm.py RUN --splits val --tag _abbrev   (runs/abbrev-diag.sh)
"""
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "data/release/rows/benchmark"

RCT = {"RCTs": "randomised controlled trials"}
ABBREV = {
    "CD005139": {"AMD": "age-related macular degeneration", "CNV": "choroidal neovascularisation",
                 "OCT": "optical coherence tomography", "VEGF": "vascular endothelial growth factor",
                 "LogMAR": "logarithm of the minimum angle of resolution", **RCT},
    "CD005253": {"CLD": "chronic lung disease", "TSH": "thyroid-stimulating hormone"},
    "CD007868": {"DFS": "decayed and filled surfaces", "DMFS": "decayed, missing and filled surfaces",
                 "DS": "decayed surfaces", "FS": "filled surfaces"},
    "CD008018": {"GnRH": "gonadotropin-releasing hormone", "LH": "luteinising hormone",
                 "AMH": "anti-Müllerian hormone"},
    "CD008170": {"RAS": "renin-angiotensin system", "ACE": "angiotensin-converting enzyme",
                 "ARBs": "angiotensin receptor blockers", "BP": "blood pressure", "CCBs": "calcium channel blockers",
                 "CV": "cardiovascular", "MI": "myocardial infarction", "ESRF": "end-stage renal failure", **RCT},
    "CD010778": {"LGCS": "low-grade chondrosarcoma", **RCT},
    "CD011380": {"ISD": "infantile seborrhoeic dermatitis"},
    "CD012223": {"CPC": "cyclophotocoagulation", "ECP": "endoscopic cyclophotocoagulation",
                 "YAG": "yttrium aluminium garnet"},
    "CD012347": {"COPD": "chronic obstructive pulmonary disease",
                 "DSM": "Diagnostic and Statistical Manual of Mental Disorders", "FVC": "forced vital capacity"},
    "CD012521": {"SNS": "social networking site", "SNSs": "social networking sites"},
    "CD012930": {"COPD": "chronic obstructive pulmonary disease", "LABA": "long-acting beta2-agonist",
                 "LAMA": "long-acting muscarinic antagonist", "ICS": "inhaled corticosteroids",
                 "CI": "confidence interval"},
}


def expand(criteria: str, abbrev: dict) -> str:
    for a, long in abbrev.items():
        pat = re.compile(r"(?<![\w])" + re.escape(a) + r"(?![\w])")
        assert pat.search(criteria), a
        criteria = pat.sub(f"{long} ({a})", criteria, count=1).replace("an social networking", "a social networking")
    return criteria


titles = {}
for line in open(ROOT / "data/release_title/rows/benchmark/val.jsonl"):
    r = json.loads(line)
    titles.setdefault(r["id"].split("|")[0], r["state"]["review"]["title"])

rows = [json.loads(l) for l in open(SRC / "val.jsonl")]
meta = open(SRC / "val.meta.jsonl").read()
for name, f in [("release_abbrev", lambda rid, c: expand(c, ABBREV.get(rid, {}))),
                ("release_titletext", lambda rid, c: f"Review title: {titles[rid]}\n{c}")]:
    out = ROOT / "data" / name / "rows/benchmark"
    out.mkdir(parents=True, exist_ok=True)
    cache, shown = {}, set()
    with open(out / "val.jsonl", "w") as fo:
        for r in rows:
            rid = r["id"].split("|")[0]
            c = r["state"]["review"]["criteria"]
            if rid not in cache:
                cache[rid] = f(rid, c)
            assert set(r["state"]["review"]) == {"criteria"}
            r = {**r, "state": {**r["state"], "review": {"criteria": cache[rid]}}}
            fo.write(json.dumps(r, ensure_ascii=False) + "\n")
    (out / "val.meta.jsonl").write_text(meta)
    print(f"{name}: {len(rows):,} rows, {len(cache)} reviews, "
          f"{sum(cache[k] != c for k, c in {r['id'].split('|')[0]: r['state']['review']['criteria'] for r in rows}.items())} changed")
