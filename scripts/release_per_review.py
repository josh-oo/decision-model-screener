"""Per-review values behind every significance test of the paper -> release/results/per_review.tsv, from the cached
results (nothing is scored). Then runs release/screener/significance.py on it and checks its p-values against the
cached test files the paper's numbers come from.

  .venv/bin/python scripts/release_per_review.py
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "release"))
from screener import significance  # noqa: E402
from screener.metrics import per_review  # noqa: E402

R = ROOT / "results"
SIZES = ("0.8B", "4B", "9B")
RANKING = ["MAP", "WSS@95%", "TNR@95%"]
LEVEL = {"abs": "abstract", "final": "content"}
parts = []


def add(table, df, names, system="system", metrics=None):
    df = df[df[system].isin(names)]
    if metrics:
        df = df[df.metric.isin(metrics)]
    parts.append(pd.DataFrame({"table": table, "system": df[system].map(names), "level": df.level.replace(LEVEL),
                               "metric": df.metric, "review_id": df.review_id, "value": df.value}))


FT = {f"fine-tuned {s}": f"PicoJev-{s}" for s in SIZES}
API = {"Jev (API)": "Jev", "LGAR (API)": "LGAR", "BM25": "BM25"}
add("main", pd.read_csv(R / "test_all/per_review.csv"), metrics=RANKING,
    names={**FT, **{f"untrained {s}": f"OneJev-{s}" for s in SIZES}, **API, "monoT5-3B": "monoT5-3B", "MedCPT bi-encoder": "MedCPT"})
add("roc", pd.read_csv(R / "roc/per_review.csv"), {**FT, **API})

d = pd.read_csv(R / "akinseloyin_ablation/per_review.csv")
d["system"] = d.group + "|" + d.model.where(d.model == "fine-tuned", "base") + "|" + d.format
add("questions", d, metrics=RANKING, names={**{f"{s}|fine-tuned|questions": f"PicoJev-{s}, questions" for s in SIZES},
                                             **{f"{s}|base|questions": f"OneJev-{s}, questions" for s in SIZES},
                                             **{f"{s}|fine-tuned|single": f"PicoJev-{s}, all criteria" for s in SIZES}})
p = pd.read_csv(ROOT / "data/raw/akinseloyin2024qa/appendix_c.csv").query("variant == 'GPT QA Soft Composite ReRank'")
p = p.rename(columns={"review": "review_id", "WSS@95": "WSS@95%"}).melt("review_id", ["MAP", "WSS@95%"], "metric")
add("questions", p.assign(system="pub", level="abstract", value=100 * p.value), {"pub": "Akinseloyin et al. (published)"})

d = pd.read_csv(R / "criteria_swap/per_review.csv").query("level == 'abstract'")
d["system"] = d.system + "|" + d.variant
add("swap", d, metrics=["MAP", "WSS@95%"], names={
    f"{s}|{k}": f"PicoJev-{s}, {v}" for s in SIZES
    for k, v in (("own", "own criteria"), ("swap", "other criteria"), ("nocrit", "no criteria"))})

for name, run in {"Cochrane -> CLEF": "0.8B_cochrane_lr0.0001_dta_cont", "Cochrane only": "0.8B_cochrane_lr0.0001",
                  "CLEF, 1 epoch": "0.8B_base_dta", "CLEF, 13 epochs": "0.8B_base_dta_2600steps"}.items():
    d = pd.concat(per_review(pd.read_json(ROOT / f"runs/final/{run}_seed{s}/vllm/val_scores.jsonl", lines=True))
                  for s in (1, 2, 3)).groupby(["level", "review_id", "metric"], as_index=False).value.mean()
    add("stages", d.assign(system=name), {name: name}, metrics=RANKING)

d = pd.read_csv(R / "reranker_ablation/per_review.csv").query("split == 'test'")
d["system"] = d.group + "|" + d.system
names = {}
for g, rr, dm in (("0.6B/0.8B", "0.6B", "0.8B"), ("4B", "4B", "4B"), ("8B/9B", "8B", "9B")):
    names |= {f"{g}|dm_ft": f"PicoJev-{dm}", f"{g}|rr_ft": f"Reranker-{rr}, fine-tuned"}
add("reranker", d, names, metrics=RANKING)

d = pd.read_csv(R / "leakage_search_synergy/title/synergy_per_review.csv").query("variant == 'all'")
d = d.rename(columns={"review": "review_id", "WSS": "WSS@95%"}).melt(["review_id", "system"], ["MAP", "WSS@95%"], "metric")
add("synergy", d.assign(level="content"), {n: n for n in d.system.unique() if n.startswith("PicoJev") or
                                           n in ("ASReview TF-IDF", "ASReview mxbai", "ASReview e5")})

ks = ["R@100", "R@1000", "R@5000", "R@50000", "AP"]
b = pd.read_csv(R / "dense_search/bm25_pubmed_per_review.csv").query("labels == 'CLEF abs'").rename(columns={"review": "review_id"})
b[ks] *= 100
b = b.melt(["review_id", "system"], ks, "metric").replace({"metric": {"AP": "MAP"}}).assign(level="abstract")
add("subtask1", b, {"BM25 (title)": "BM25", "MedCPT (title)": "MedCPT"})
t = pd.read_csv(R / "dense_search/title_pool_per_review.csv").query("pool == 'title' and labels == 'abs'")
t = t.rename(columns={"review": "review_id", "m": "system"}).melt(["review_id", "system"], ks, "metric")
t = t.replace({"metric": {"AP": "MAP"}}).assign(level="abstract")
add("subtask1", t, {"0.8B": "PicoJev-0.8B", "9B": "PicoJev-9B"})
x, y = (f[f.system.isin(["MedCPT", "MedCPT (title)"])].set_index(["metric", "review_id"]).value.sort_index() for f in (b, t))
assert np.allclose(x, y.reindex(x.index)), "the two MedCPT sources differ"

d = pd.read_csv(R / "equal_budget_pools/title/per_review.csv").query("variant == 'all' and labels == 'abs'")
d["system"] = d.system + "|" + d.pool
d = d.rename(columns={"review": "review_id"}).melt(["review_id", "system"], ["R@25%", "R@50%", "R@100%"], "metric")
add("budget", d.assign(level="abstract"), {f"{s}|{k}": f"PicoJev-{s}, {v}" for s in ("0.8B", "9B")
                                            for k, v in (("dense", "dense"), ("boolean", "Boolean"), ("union", "union"))})

out = pd.concat(parts, ignore_index=True)
assert out.value.notna().all() and not out.duplicated(["table", "system", "level", "metric", "review_id"]).any()
significance.PER_REVIEW.parent.mkdir(exist_ok=True)
out.to_csv(significance.PER_REVIEW, sep="\t", index=False, lineterminator="\n")
print(f"{len(out):,} values -> {significance.PER_REVIEW.relative_to(ROOT)}")

# --- check against the cached tests -----------------------------------------------------------------------------------
res = significance.run()


def check(family, ref, a, b, level="level", metric="metric", p="p Holm", tol=1.5e-4):
    """ref: cached tests; a, b: system names per row."""
    ref = pd.DataFrame({"A": a, "B": b, "level": ref[level].replace(LEVEL) if level in ref else "abstract",
                        "metric": ref[metric].replace({"AP": "MAP", "WSS": "WSS@95%"}), "ref": ref[p]})
    m = res[res.family == family].merge(ref, on=["A", "B", "level", "metric"], how="outer", indicator=True)
    assert (m._merge == "both").all(), (family, m[m._merge != "both"])
    diff = (m["p Holm"] - m.ref).abs().max()
    assert ((m["p Holm"] < 0.05) == (m.ref < 0.05)).all(), family
    assert tol is None or diff <= tol, (family, diff)
    print(f"{family}: {len(m)} tests, {(m.ref < .05).sum()} significant, largest difference of p Holm {diff:.5f}")


mk = pd.read_csv(R / "test_all/markers.csv")
other = {**API, "monoT5-3B": "monoT5-3B", "MedCPT bi-encoder": "MedCPT"}
for g, fam in (("All", "all reviews"), ("Intervention", "Intervention"), ("DTA", "DTA"), ("qualitative", "Qualitative"),
               ("prognosis", "Prognosis")):
    m = mk[mk.group == g]
    check(f"main results, {fam}", m, m.system.map(FT), m.vs.map(other))
m = pd.read_csv(R / "test_all/paired.csv").query("family == 'trained'")
s = m.comparison.str.split().str[-1]
check("fine-tuned vs base model", m, "PicoJev-" + s, "OneJev-" + s)
m = pd.read_csv(R / "roc/paired.csv")
c = m.comparison.str.split(" - ", expand=True)
check("ROC-AUC", m, c[0].map(FT), c[1].map(API))
A = R / "akinseloyin_ablation"
m = pd.concat([pd.read_csv(A / f).assign(kind=k) for f, k in (("markers.csv", "m"), ("vs_published.csv", "q"),
                                                              ("vs_published_single.csv", "s"))], ignore_index=True)
m["level"] = m.level.fillna("abstract")
check("per-criterion questions", m, "PicoJev-" + m.group + m.kind.map({"s": ", all criteria"}).fillna(", questions"),
      ("OneJev-" + m.group + ", questions").where(m.kind == "m", "Akinseloyin et al. (published)"), p="p Holm 30")
m = pd.read_csv(R / "criteria_swap/tests.csv").query("level == 'abstract'")
check("criteria swap", m, "PicoJev-" + m.system + ", " + m.variant.map({"swap": "other criteria", "nocrit": "no criteria"}),
      "PicoJev-" + m.system + ", own criteria", p="p_holm")
m = pd.read_csv(R / "continued/clef_only_markers.csv")
check("training stages", m, m.row.map({"cochrane": "Cochrane only", "clef1": "CLEF, 1 epoch", "clef2600": "CLEF, 13 epochs"}),
      "Cochrane -> CLEF")
m = pd.read_csv(R / "reranker_ablation/markers_test.csv")
check("reranker", m, m.group.map({"0.6B/0.8B": "PicoJev-0.8B", "4B": "PicoJev-4B", "8B/9B": "PicoJev-9B"}),
      m.group.map({"0.6B/0.8B": "Reranker-0.6B, fine-tuned", "4B": "Reranker-4B, fine-tuned", "8B/9B": "Reranker-8B, fine-tuned"}))
m = pd.read_csv(R / "synergy_test/asreview_each_tests.csv").query("variant == 'all'").assign(level="content")
check("SYNERGY+", m, m.ours, m.theirs, p="p_holm", tol=1e-3)   # cached: Holm over p-values already rounded to 4 digits
# cached: two families (BM25 5 tests, PicoJev 8); here the table's 13 tests together, the rule stated in the paper
m = pd.read_csv(R / "dense_search/title_final_tests.csv")
m = m[m.a.isin(["BM25 (title)", "0.8B", "9B"])]
check("search over PubMed", m, m.a.map({"BM25 (title)": "BM25", "0.8B": "PicoJev-0.8B", "9B": "PicoJev-9B"}), "MedCPT",
      p="p_holm", tol=None)
m = pd.read_csv(R / "equal_budget_pools/title/tests.csv").query("variant == 'all' and labels == 'abs'")
c = m.comparison.str.replace("boolean", "Boolean").str.split(" - ", expand=True)
check("equal reading budget", m.drop(columns="level", errors="ignore"), "PicoJev-" + m.system + ", " + c[0],
      "PicoJev-" + m.system + ", " + c[1], metric="budget", p="p_holm")
