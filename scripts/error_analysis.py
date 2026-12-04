"""Qualitative error analysis of the frozen fine-tuned models (PicoJev 0.8B seeds 1-3, 4B, 9B) on all 31 CLEF TAR 2019
test reviews. Nothing is re-scored: reads the cached vLLM score files (runs/final/<run>/vllm/{test,test_other}_scores.jsonl)
and Jev's cached scores (results/jev_release/<split>/scores.csv). No model or setting is chosen from this.

Per record: P(include) of each model, its rank within the review (1 = top), whether it falls below the model's
val-fitted threshold (results/test_all/fixed_threshold.csv, rule of 2026-11-29).

Error sets (abstract-level labels unless stated):
- missed: abstract-level include below the 9B threshold; `shared` = below threshold for all of 0.8B (mean p), 4B, 9B.
  `content` = also a content-level (final) include, the costly misses.
- false_pos: abstract-level exclude in the top 1% of every fine-tuned model's ranking (score >= p of the 9B's top 1%).

  .venv/bin/python scripts/error_analysis.py
  -> results/error_analysis/{records.csv,missed.csv,false_pos.csv,summary.md}: ids, labels, scores (committed)
  -> results/error_analysis/text/{missed,false_pos}.jsonl: the same rows with title, criteria and record text, for reading
     the errors (not committed: abstracts are downloaded data)
"""
import json
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "results/error_analysis"
OUT.mkdir(parents=True, exist_ok=True)
SPLITS = ("test", "test_other")
RUNS = {"0.8B s1": "0.8B_cochrane_lr0.0001_dta_cont_seed1", "0.8B s2": "0.8B_cochrane_lr0.0001_dta_cont_seed2",
        "0.8B s3": "0.8B_cochrane_lr0.0001_dta_cont_seed3", "4B": "4B_cochrane_lr0.0001_dta_cont_seed1",
        "9B": "9B_cochrane_lr0.0001_dta_cont_seed1"}
thr = pd.read_csv(ROOT / "results/test_all/fixed_threshold.csv").set_index("model").threshold

frames = []
for split in SPLITS:
    df = None
    for name, run in RUNS.items():
        s = pd.read_json(ROOT / f"runs/final/{run}/vllm/{split}_scores.jsonl", lines=True)
        s = s.rename(columns={"p": f"p {name}"})
        df = s if df is None else df.merge(s[["review_id", "record_id", f"p {name}"]], on=["review_id", "record_id"])
    jev = pd.read_csv(ROOT / f"results/jev_release/{split}/scores.csv")[["review_id", "record_id", "p"]]
    df = df.merge(jev.rename(columns={"p": "p Jev"}), on=["review_id", "record_id"], how="left")
    meta = pd.read_json(ROOT / f"data/release/rows/benchmark/{split}.meta.jsonl", lines=True)
    rows = [json.loads(l) for l in open(ROOT / f"data/release/rows/benchmark/{split}.jsonl")]
    text = pd.DataFrame({"review_id": [r["id"].split("|")[0] for r in rows],
                         "record_id": [r["id"].split("|", 1)[1] for r in rows],
                         "criteria": [r["state"]["review"]["criteria"] for r in rows],
                         "record": [json.loads(r["question"]["instructions"].split("Record:\n", 1)[1]) for r in rows]})
    df = df.merge(text, on=["review_id", "record_id"])
    frames.append(df.assign(split=split))
df = pd.concat(frames, ignore_index=True)
assert len(df) == 82_421, len(df)

df["p 0.8B"] = df[[f"p 0.8B s{i}" for i in (1, 2, 3)]].mean(axis=1)
models = ["0.8B", "4B", "9B", "Jev"]
for m in models:
    df[f"rank {m}"] = df.groupby("review_id")[f"p {m}"].rank(ascending=False, method="min")
    df[f"pct {m}"] = df[f"rank {m}"] / df.groupby("review_id").review_id.transform("size")
for m in ("4B", "9B"):
    df[f"below {m}"] = df[f"p {m}"] < thr[m]
df["below 0.8B"] = pd.concat([df[f"p 0.8B s{i}"] < thr[f"0.8B s{i}"] for i in (1, 2, 3)], axis=1).sum(axis=1) >= 2
df["below Jev"] = df["p Jev"] < 0.5  # Jev's scale has no val-fitted threshold here; 0.5 only for orientation
# Which reference list of the review names the record (by PMID). Our lists are the Cochrane version current for CLEF TAR
# 2019 (2017-2019) for 29 of the 31 test reviews; CD011686 (pub3, 2024) and CD012768 (pub4, 2025) were updated later,
# so their lists are not used (checked 2026-12-03 from the citation dates of data/raw/cochrane_html/html/).
UPDATED = {"CD011686", "CD012768"}
LISTS = ("included", "excluded", "awaitingAssessmentStudies", "ongoingStudies", "additionalReferences")
listed = {}
for line in open(ROOT / "data/processed/cochrane/references.jsonl"):
    r = json.loads(line)
    rid = r["doi"].split(".")[2]
    if rid in UPDATED:
        continue
    for lst in LISTS:
        for st in r.get(lst, []):
            for rep in st["reports"]:
                if rep.get("pmid"):
                    listed.setdefault((rid, f"pmid:{rep['pmid']}"), lst)
df["cochrane_list"] = [listed.get((a, b), "") for a, b in zip(df.review_id, df.record_id)]
df["has_abstract"] = df.record.map(lambda r: bool(r.get("abstract")))
df["title"] = df.record.map(lambda r: r.get("title", ""))

inc = df[df.label_abstract == 1]
missed = inc[inc["below 9B"]].copy()
missed["shared"] = missed["below 0.8B"] & missed["below 4B"]
missed["content"] = missed.label_final == 1
fp = df[(df.label_abstract == 0) & (df[["pct 0.8B", "pct 4B", "pct 9B"]].max(axis=1) <= 0.01)].copy()

cols = ["split", "review_id", "record_id", "label_abstract", "label_final", "cochrane_list", "has_abstract"] + \
       [f"p {m}" for m in models] + [f"pct {m}" for m in models] + [f"below {m}" for m in models]
df[cols].to_csv(OUT / "records.csv", index=False)
missed = missed.sort_values(["content", "p 9B"], ascending=[False, True])
fp = fp.sort_values("p 9B", ascending=False)
missed[cols + ["shared", "content"]].to_csv(OUT / "missed.csv", index=False)
fp[cols].to_csv(OUT / "false_pos.csv", index=False)
TEXT = OUT / "text"
TEXT.mkdir(exist_ok=True)
text_cols = ["title", "criteria", "record"]
missed[cols + ["shared", "content"] + text_cols].to_json(TEXT / "missed.jsonl", orient="records", lines=True,
                                                          force_ascii=False)
fp[cols + text_cols].to_json(TEXT / "false_pos.jsonl", orient="records", lines=True, force_ascii=False)

n_inc, n_fin = len(inc), int(inc.label_final.sum())
with open(OUT / "summary.md", "w") as f:
    f.write(f"# Error analysis, 31 test reviews (frozen models, cached scores)\n\n"
            f"Abstract-level includes: {n_inc} ({n_fin} also content-level).\n\n"
            f"Missed by the 9B (below its val-fitted threshold {thr['9B']}): {len(missed)} "
            f"({int(missed.content.sum())} content-level); below threshold for all three sizes: {int(missed.shared.sum())} "
            f"({int((missed.shared & missed.content).sum())} content-level).\n"
            f"Of the 9B misses, Jev also below 0.5: {int(missed['below Jev'].sum())}; without abstract: "
            f"{int((~missed.has_abstract).sum())} (all includes without abstract: {int((~inc.has_abstract).sum())}).\n\n"
            f"False positives in the top 1% of all three sizes: {len(fp)}.\n\n")
    g = missed.groupby("review_id").agg(missed=("record_id", "size"), content=("content", "sum"))
    g["includes"] = inc.groupby("review_id").size()
    f.write("## Misses per review (9B)\n\n" + g.sort_values("missed", ascending=False).to_markdown() + "\n")
print(open(OUT / "summary.md").read())

with open(OUT / "summary.md", "a") as f:
    f.write("\n## Cochrane reference list of each record (by PMID; CLEF-era versions, CD011686 and CD012768 left out)\n\n")
    tab = pd.DataFrame({"all includes (abs)": inc.cochrane_list.value_counts(),
                        "9B misses": missed.cochrane_list.value_counts(),
                        "9B misses, content": missed[missed.content].cochrane_list.value_counts(),
                        "top-1% false pos": fp.cochrane_list.value_counts()}).fillna(0).astype(int)
    tab.index = [i or "(not listed)" for i in tab.index]
    f.write(tab.to_markdown() + "\n")
print(tab.to_markdown())
