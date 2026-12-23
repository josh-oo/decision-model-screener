"""CD011558 (qualitative test review): where the records awaiting assessment rank, and AP if they counted as includes.

Post hoc, from cached scores (results/error_analysis/records.csv, scripts/error_analysis.py); nothing is re-scored.
0.8B = mean score of 3 seeds, so its AP differs slightly from the seed-mean AP of the main table. FINDINGS entry 92.
"""
import csv
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "results/error_analysis/cd011558.csv"


def ap(hits):
    n, total = 0, 0.0
    for i, hit in enumerate(hits, 1):
        if hit:
            n += 1
            total += n / i
    return 100 * total / n


with open(ROOT / "results/error_analysis/records.csv") as f:
    rows = [r for r in csv.DictReader(f) if r["review_id"] == "CD011558"]

out = []
for system in ["0.8B", "4B", "9B", "Jev"]:
    ranked = sorted(rows, key=lambda r: -float(r[f"p {system}"]))
    inc = [r["label_abstract"] == "1" for r in ranked]
    wait = [r["cochrane_list"] == "awaitingAssessmentStudies" for r in ranked]
    out.append({
        "system": system, "records": len(rows), "includes": sum(inc), "awaiting": sum(wait),
        "include_ranks": " ".join(str(i) for i, x in enumerate(inc, 1) if x),
        "awaiting_top10": sum(wait[:10]), "awaiting_top50": sum(wait[:50]), "awaiting_top100": sum(wait[:100]),
        "ap": round(ap(inc), 1), "ap_awaiting_as_include": round(ap([a or b for a, b in zip(inc, wait)]), 1),
    })
with open(OUT, "w", newline="") as f:
    w = csv.DictWriter(f, out[0].keys())
    w.writeheader()
    w.writerows(out)
print(OUT.read_text())
