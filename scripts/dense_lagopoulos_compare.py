"""Search without a Boolean query: our frozen dense-search rankings in the metrics of Lagopoulos & Tsoumakas (2020,
arXiv 2011.09752, "From Protocol to Screening"), on their CLEF TAR 2019 Task 1 intervention test reviews and labels.

Rankings (20 intervention test reviews, top K = 50,000 of the HyDE-Llama MedCPT search, frozen score files of
runs/dense-cont.sh and runs/dense-9b-cont.sh; nothing is re-scored):
- MedCPT: the dense-search order (dense_rank), our first stage
- 0.8B seed 1-3 / 9B: the same 50k records ordered by P(include) of the continued-adapter models
Labels (data/raw/sakrifor_tar_2019task1, their fork of the CLEF-TAR repo, commit in COMMIT):
- task1.test.abs / .content.intervention.2019.qrels: official CLEF TAR 2019 Task 1 qrels (positives only: the
  Boolean-set includes plus includes outside the Boolean search, FINDINGS 68)
- task1.test.new.intervention.2020.qrels: their updated content-level labels (Cochrane included studies scraped,
  EXISTS + NEW), the labels of their Tables 3, 4 and 8
Every relevant PMID counts in the denominator, also if it is outside our top 50k or outside the date range.
Metrics per review, then macro mean (as tar_eval): R@k = relevant in the top k / all relevant; AP over the full
ranked list (50k; relevant not retrieved add 0); AP@5000 = AP over the top 5000 (CLEF Task 1 run cap), same
denominator; last_rel = rank of the last relevant found in the list.

  .venv/bin/python scripts/dense_lagopoulos_compare.py
Outputs: results/dense_search/lagopoulos_per_review.csv, lagopoulos_compare.md
"""
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
R = ROOT / "runs" / "final"
Q = ROOT / "data/raw/sakrifor_tar_2019task1/2019-TAR/Task1/Testing/Intervention"
OUT = ROOT / "results" / "dense_search"
RUNS = {f"0.8B s{s}": f"0.8B_cochrane_lr0.0001_dta_cont_seed{s}" for s in (1, 2, 3)}
RUNS["9B"] = "9B_cochrane_lr0.0001_dta_cont_seed1"
THEIR16 = sorted(p.name for p in (Q / "topics").iterdir())
KS = (100, 1000, 5000, 50000)


def qrels():
    out = {}
    for name in ("abs", "content"):
        q = pd.read_csv(Q / f"qrels/task1.test.{name}.intervention.2019.qrels", sep=r"\s+", header=None,
                        names=["topic", "it", "pmid", "rel"], dtype=str)
        out[f"CLEF {name}"] = q[q.rel == "1"].groupby("topic").pmid.apply(set).to_dict()
    q = pd.read_csv(Q / "qrels/task1.test.new.intervention.2020.qrels", dtype=str)
    out["L&T 2020"] = q[q.relevance == "1"].groupby("id").document.apply(set).to_dict()
    return out


def metrics(ranked, rel):
    hit = np.array([p in rel for p in ranked])
    pos = np.flatnonzero(hit) + 1
    prec = np.arange(1, len(pos) + 1) / pos
    m = {f"R@{k}": (pos <= k).sum() / len(rel) for k in KS}
    m["AP"] = prec.sum() / len(rel)
    m["AP@5000"] = prec[pos <= 5000].sum() / len(rel)
    m["last_rel"] = pos.max() if len(pos) else np.nan
    m["n_rel"] = len(rel)
    return m


Ql = qrels()
rows = []
for run_name, run in RUNS.items():
    for f in sorted((R / run / "vllm_dense").glob("dense_test_*_scores.jsonl")):
        d = pd.read_json(f, lines=True)
        rid = d.review_id.iloc[0]
        d["pmid"] = d.record_id.str.removeprefix("pmid:")
        # official Task 1 abstract qrels = our Boolean-set abstract-level includes (Task 2 labels)?
        if run_name == "0.8B s1":
            ours = set(d[d.label_abstract == 1].pmid)
            assert ours <= Ql["CLEF abs"][rid], rid
        orders = {run_name: d.sort_values("p", ascending=False, kind="stable").pmid.tolist()}
        if run_name == "0.8B s1":
            orders["MedCPT"] = d.sort_values("dense_rank").pmid.tolist()
        for rk, ranked in orders.items():
            for lab, qd in Ql.items():
                if rid in qd:
                    rows.append(dict(ranking=rk, review=rid, labels=lab, their16=rid in THEIR16,
                                     **metrics(ranked, qd[rid])))
df = pd.DataFrame(rows)
OUT.mkdir(parents=True, exist_ok=True)
df.to_csv(OUT / "lagopoulos_per_review.csv", index=False)

cols = [f"R@{k}" for k in KS] + ["AP", "AP@5000", "last_rel"]


def table(sub):
    g = sub.groupby(["labels", "ranking"])[cols].mean()
    g["n"] = sub.groupby(["labels", "ranking"]).review.nunique()
    # 0.8B: mean over seeds
    out = []
    for lab in g.index.get_level_values(0).unique():
        x = g.loc[lab]
        for rk in ("MedCPT", "0.8B", "9B"):
            r = x.loc[[i for i in x.index if i.startswith(rk)]].mean() if rk == "0.8B" else x.loc[rk]
            out.append(dict(labels=lab, ranking=rk + (" (3 seeds)" if rk == "0.8B" else ""), **r.to_dict()))
    t = pd.DataFrame(out)
    for c in cols[:-1]:
        t[c] = (100 * t[c]).round(1) if c.startswith("R@") else t[c].round(3)
    t["last_rel"] = t["last_rel"].round(0).astype(int)
    t["n"] = t["n"].astype(int)
    return t.to_markdown(index=False)


L = ["# Dense search in the metrics of Lagopoulos & Tsoumakas (2020)", "",
     "Macro means over reviews. Recall in %. AP over the full 50k list; AP@5000 over the top 5000. last_rel: rank of the "
     "last relevant found (mean over reviews). Labels: official CLEF TAR 2019 Task 1 qrels (abs, content; positives only, "
     "not limited to the Boolean set, FINDINGS 68) and L&T's updated 2020 content-level qrels.", "",
     "## Their 16 intervention test reviews", "", table(df[df.their16]), "",
     "## All 20 intervention test reviews (L&T 2020 labels exist for 19)", "", table(df), "",
     "## Their numbers (paper, test set; 26 reviews of 4 types unless stated; labels L&T 2020)", "",
     "| System | R@100 | R@5000 | MAP | last_rel |", "|---|---|---|---|---|",
     "| Initial retrieval (Elasticsearch, title + objective), Table 3 | | 50.57 | 0.0405 | 50218 |",
     "| Inter-review ranker, Table 3 | | 55.73 | 0.049 | 18325 |",
     "| Intra-review ranker (uses review's own labels), Table 3 | | 72.35 | 0.0985 | 5638 |",
     "| Hybrid (Sent2Vec), Table 8 | 18.81 | 73.27 | 0.0970 | |",
     "| AUTO-TAR, Table 8 | | 70.37 | 0.0933 | |",
     "| PubMed, Table 8 | | 31.40 | 0.0155 | |",
     "| Intervention row, Table 4 (split not stated): primary / inter / intra | | 64.03 / 64.60 / 82.30 | "
     "0.0417 / 0.0480 / 0.0923 | |"]
(OUT / "lagopoulos_compare.md").write_text("\n".join(L) + "\n")
print("\n".join(L))
