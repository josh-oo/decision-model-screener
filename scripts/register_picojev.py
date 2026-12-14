"""Expert assessment rerun (user, 2026-12-14): the register pilot of scripts/gepa_pubmed_search.py with the pipeline of
Section 6 (scripts/dense_search.py) and the paper's models instead of the pilot's query search and distilled 0.8B.

Changed against the pilot: HyDE by Llama-3.3-70B (the Section 6 generator, same prompt) instead of the one-sentence
query; K = 50,000 instead of 200,000; PicoJev-0.8B (seed 1, named before the run) and PicoJev-9B instead of the
distilled 0.8B. Kept: the GEPA criteria of FINDINGS 32, the date limit (Entrez date <= the register's last entry,
2025-01-13; no lower bound), the register linking (data/processed/gepa_pubmed/registry.jsonl, all of the baseline),
and the selection of the 30: score >= 0.5, not linked to a register report, trial words in title or abstract, highest
score first (ties by dense rank).

  .venv/bin/python scripts/register_picojev.py hyde                         # OpenRouter, cached
  CUDA_VISIBLE_DEVICES=0 .venv/bin/python scripts/register_picojev.py search
  .venv/bin/python scripts/register_picojev.py rows
  (score: runs/register-picojev.sh)
  .venv/bin/python scripts/register_picojev.py report
"""
import argparse, csv, glob, gzip, json, re, sys
from multiprocessing import Pool
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "src"), str(ROOT / "scripts"), str(ROOT / "release")]
import expansion_dense as xd  # noqa: E402
import gepa_pubmed_search as g  # noqa: E402
from screening import parse_pubmed_xml  # noqa: E402
from screener.prompt import row  # noqa: E402

K = 50_000
GEN = "llama"
RID = "meerkat"
DATA = ROOT / "data" / "register"                 # SCREENER_DATA for scripts/score_vllm.py
ROWS = DATA / "rows" / "benchmark"
RUNOUT = ROOT / "runs" / "register_picojev"
OUT = ROOT / "results" / "register_picojev"
RUNS = ROOT / "runs" / "final"
MODELS = {"PicoJev-0.8B": "0.8B_cochrane_lr0.0001_dta_cont_seed1", "PicoJev-9B": "9B_cochrane_lr0.0001_dta_cont_seed1"}
SPLIT = "register"
TAG = "_register"
N_LIST = 30
TRIAL = re.compile(r"random|controlled trial|placebo|double.blind|single.blind|\btrial\b", re.I)  # as the pilot


def cmd_hyde(args):
    h = g.hyde(GEN)                               # cached in data/raw/gepa_pubmed/hyde_llama.json
    u = h["response"].get("usage", {})
    print(f"[{h['response'].get('model')}, {u.get('prompt_tokens')}+{u.get('completion_tokens')} tok, "
          f"${u.get('cost', 0):.4f}]\n{h['title']}\n{h['abstract']}")


def cmd_search(args):
    """Exact fp16 dot product over all baseline embeddings (as dense_search.py), Entrez date <= ED_MAX, top 1M kept."""
    import torch
    from transformers import AutoModel, AutoTokenizer
    h = g.hyde(GEN)
    with torch.no_grad():
        tok = AutoTokenizer.from_pretrained(xd.MODELS / "MedCPT-Article-Encoder")
        m = AutoModel.from_pretrained(xd.MODELS / "MedCPT-Article-Encoder").cuda().eval()
        e = tok([[h["title"], h["abstract"]]], truncation=True, padding=True, max_length=512,
                return_tensors="pt").to("cuda")
        Q = m(**e).last_hidden_state[:, 0, :].half()
        scores, pmids = [], []
        for f in sorted(glob.glob(str(xd.EMB / "pubmed26n*.npz"))):
            z = np.load(f)
            s = (Q @ torch.from_numpy(z["emb"]).cuda().T).float()
            s[:, torch.from_numpy(z["entrez"]).cuda() > g.ED_MAX] = float("-inf")
            scores.append(s)
            pmids.append(z["pmid"])
        S, pm = torch.cat(scores, 1)[0], np.concatenate(pmids)
        n_valid = int(torch.isfinite(S).sum())
        v, idx = torch.topk(S, min(xd.TOPK, n_valid))
    RUNOUT.mkdir(parents=True, exist_ok=True)
    np.savez(RUNOUT / f"hyde-{GEN}.npz", pmid=pm[idx.cpu().numpy()], score=v.cpu().numpy(), n_valid=n_valid)
    print(f"{n_valid:,} records in date range, top-1 score {float(v[0]):.2f}")


def parse(job):
    name, wanted = job
    found = parse_pubmed_xml(gzip.open(g.SRC / name).read())
    return {p: found[p] for p in wanted}


def cmd_rows(args):
    z = np.load(RUNOUT / f"hyde-{GEN}.npz")
    pm, sc = [str(p) for p in z["pmid"][:K]], z["score"][:K]
    want = set(pm)
    jobs = []
    for f in sorted(glob.glob(str(xd.EMB / "pubmed26n*.npz"))):
        hit = [str(p) for p in np.load(f)["pmid"] if str(p) in want]
        if hit:
            jobs.append((Path(f).name.replace(".npz", ".xml.gz"), hit))
    text = {}
    with Pool(48) as pool:
        for d in pool.imap_unordered(parse, jobs):
            text.update(d)
    assert want <= set(text), f"{len(want - set(text))} PMIDs without text"
    criteria = g.CRITERIA.read_text().strip()
    ROWS.mkdir(parents=True, exist_ok=True)
    with open(ROWS / f"{SPLIT}.jsonl", "w") as fr, open(ROWS / f"{SPLIT}.meta.jsonl", "w") as fm:
        for i, (p, x) in enumerate(zip(pm, sc)):
            fr.write(json.dumps(row(RID, f"pmid:{p}", "abstract", criteria, text[p], 0), ensure_ascii=False) + "\n")
            fm.write(json.dumps({"review_id": RID, "record_id": f"pmid:{p}", "label_source": "abstract",
                                 "label_abstract": -1, "label_final": -1, "dense_rank": i + 1,
                                 "dense_score": round(float(x), 4)}) + "\n")
    rec = {p: {"title": text[p]["title"], "abstract": text[p]["abstract"]} for p in pm}
    (RUNOUT / "texts.json").write_text(json.dumps(rec, ensure_ascii=False))
    print(f"{len(pm):,} rows ({sum(bool(text[p]['abstract']) for p in pm):,} with abstract)")


def register_links():
    """PMID -> strongest link level, and the register's studies per PMID (registry.jsonl, as the pilot's report)."""
    reg = [json.loads(l) for l in open(g.PROC / "registry.jsonl")]
    how, studies = {}, {}
    for r in reg:
        for lv in reversed(g.LEVELS):
            for q in r.get("links", {}).get(lv, []):
                how[q] = lv
        for q in r["pmids"]:
            studies.setdefault(q, set()).update(r["studies"])
    findable = {s for ss in studies.values() for s in ss}
    return how, studies, findable


def cmd_report(args):
    how, studies, findable = register_links()
    z = np.load(RUNOUT / f"hyde-{GEN}.npz")
    order = [str(p) for p in z["pmid"]]
    out = {"k": K, "generator": GEN, "criteria": g.CRITERIA.name, "ed_max": g.ED_MAX, "n_valid": int(z["n_valid"]),
           "register_findable_studies": len(findable), "dense_study_recall_at_k": {}}
    for k in (1_000, 10_000, 50_000, 100_000, 200_000, 500_000, 1_000_000):
        found = set().union(*(studies.get(p, set()) for p in order[:k]))
        out["dense_study_recall_at_k"][k] = round(100 * len(found) / len(findable), 2)
    text = json.loads((RUNOUT / "texts.json").read_text())
    rank = {p: i + 1 for i, p in enumerate(order[:K])}
    pilot = [r["pmid"] for r in csv.DictReader(open(ROOT / "results" / "gepa_pubmed" / "splink" / "listed30.csv"))]
    lists = {}
    OUT.mkdir(parents=True, exist_ok=True)
    for name, run in MODELS.items():
        sc = [json.loads(l) for l in open(RUNS / run / f"vllm{TAG}" / f"{SPLIT}_scores.jsonl")]
        p = {r["record_id"][5:]: r["p"] for r in sc}
        assert len(p) == K and set(p) == set(rank), f"{name}: {len(p)} scores"
        kept = sorted((q for q in p if p[q] >= 0.5), key=lambda q: (-p[q], rank[q]))
        miss = [q for q in kept if q not in how]
        trial = [q for q in miss if TRIAL.search(text[q]["title"] + " " + (text[q]["abstract"] or ""))]
        lists[name] = trial[:N_LIST]
        out[name] = {"run": run, "kept_p>=0.5": len(kept), "kept_linked": len(kept) - len(miss),
                     "kept_not_linked": len(miss), "with_trial_words": len(trial),
                     "studies_kept": len(set().union(*(studies.get(q, set()) for q in kept))),
                     "list_dense_rank_max": max(rank[q] for q in lists[name]),
                     "list_p_min": round(p[lists[name][-1]], 4),
                     "list_overlap_pilot30": len(set(lists[name]) & set(pilot))}
        with open(OUT / f"top{N_LIST}_{name}.csv", "w", newline="") as f:
            w = csv.writer(f)
            w.writerow(["rank", "pmid", "p", "dense_rank", "in_pilot30", "title"])
            for i, q in enumerate(lists[name], 1):
                w.writerow([i, q, round(p[q], 4), rank[q], int(q in pilot), text[q]["title"]])
    # Where the 30 records the experts judged (pilot) land in this run: candidate or not, P, rank in the new lists.
    probs = {name: {json.loads(l)["record_id"][5:]: json.loads(l)["p"]
                    for l in open(RUNS / run / f"vllm{TAG}" / f"{SPLIT}_scores.jsonl")} for name, run in MODELS.items()}
    with open(OUT / f"pilot{N_LIST}_in_rerun.csv", "w", newline="") as f:
        w = csv.writer(f)
        cols = ["pilot_rank", "pmid", "dense_rank", "linked_to_register", "trial_words"]
        for name in MODELS:
            cols += [f"p_{name}", f"list_rank_{name}"]
        w.writerow(cols + ["title"])
        for i, q in enumerate(pilot, 1):
            cand = q in rank
            r = [i, q, rank.get(q, ""), int(q in how), int(bool(cand and TRIAL.search(
                text[q]["title"] + " " + (text[q]["abstract"] or ""))))]
            for name in MODELS:
                r += [round(probs[name][q], 4) if cand else "",
                      lists[name].index(q) + 1 if q in lists[name] else ""]
            w.writerow(r + [text[q]["title"] if cand else ""])
        out["pilot30_in_candidates"] = sum(q in rank for q in pilot)
        for name in MODELS:
            out[f"pilot30_p>=0.5_{name}"] = sum(q in rank and probs[name][q] >= 0.5 for q in pilot)
    a, b = (set(v) for v in lists.values())
    out["overlap_0.8B_9B"] = len(a & b)
    out["union_0.8B_9B"] = len(a | b)
    out["union_new_vs_pilot30"] = len((a | b) - set(pilot))
    (OUT / "summary.json").write_text(json.dumps(out, indent=2))
    print(json.dumps(out, indent=2))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["hyde", "search", "rows", "report"])
    args = ap.parse_args()
    from screening import ROOT as _  # noqa: F401  (loads .env: OPENROUTER_API_KEY)
    globals()[f"cmd_{args.cmd}"](args)


if __name__ == "__main__":
    main()
