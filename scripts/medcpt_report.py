"""MedCPT alone, per review (user, 2026-11-28): bi-encoder (the pyramid's bottom tier) and cross-encoder, review title
as query, on val (17), test (20 Intervention) and test_other (11: DTA 8, qualitative 2, prognosis 1), both label levels.
Reads results/medcpt/per_review.csv (scripts/medcpt_rerank.py) and per_review_test_other.csv
(scripts/medcpt_test_other.py); writes results/pyramid/medcpt_per_review.{csv,md}. Percent.
"""
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
M = ROOT / "results/medcpt"
OUT = ROOT / "results/pyramid"
OUT.mkdir(parents=True, exist_ok=True)
TYPE = {**{r: "DTA" for r in ["CD008874", "CD009044", "CD011686", "CD012080", "CD012233", "CD012567", "CD012669",
                              "CD012768"]}, "CD011558": "qualitative", "CD011787": "qualitative", "CD012661": "prognosis"}
COLS = ["MAP", "WSS@95%", "TNR@95%", "R@10%", "R@20%", "R@50%"]

per = pd.concat([pd.read_csv(M / "per_review.csv"), pd.read_csv(M / "per_review_test_other.csv")])
per = per[per.system.isin(["MedCPT bi-encoder (title)", "MedCPT cross-encoder (title)"])]
per["type"] = [TYPE.get(r, "intervention") for r in per.review]
cols = [c for c in COLS if c in per]
per[cols] = per[cols] * 100
per.round(1).to_csv(OUT / "medcpt_per_review.csv", index=False)

with open(OUT / "medcpt_per_review.md", "w") as f:
    f.write("# MedCPT alone, per review (review title as query; percent)\n\n")
    for system in ("MedCPT bi-encoder (title)", "MedCPT cross-encoder (title)"):
        for split in ("val", "test", "test_other"):
            s = per[(per.system == system) & (per.split == split)]
            if s.empty:
                continue
            t = s.pivot_table(index=["type", "review"], columns="level", values=cols).round(1)
            t.columns = [f"{m} {lvl}" for m, lvl in t.columns]
            t = t[[f"{m} {lvl}" for lvl in ("abs", "content") for m in cols if f"{m} {lvl}" in t]]
            mean = s.groupby("level")[cols].mean().round(1)
            f.write(f"## {system}, {split}\n\nMacro mean: " + "; ".join(
                f"{lvl}: " + ", ".join(f"{m} {mean.loc[lvl, m]}" for m in cols) for lvl in mean.index) + "\n\n")
            if split == "test_other":
                by_type = s.groupby(["type", "level"])[cols].mean().round(1)
                f.write("Per type:\n\n" + by_type.to_markdown() + "\n\n")
            f.write(t.to_markdown() + "\n\n")
print(open(OUT / "medcpt_per_review.md").read()[:3000])
