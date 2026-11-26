"""Search without a Boolean query, dense variant: MedCPT retrieval over our local embeddings of all of PubMed
(INFERENCE.md, "MedCPT embeddings of PubMed"), seeded by one hypothetical document per review (HyDE). Coverage is
compared with LitSense seeds + PubMed similar-articles hops (FINDINGS entry 24) at the same per-review budgets.

  .venv/bin/python scripts/expansion_dense.py hyde --gen llama|opus [--only CD005139]   # OpenRouter, cached
  CUDA_VISIBLE_DEVICES=0 .venv/bin/python scripts/expansion_dense.py search   # exact search over 40M (GPU)
  .venv/bin/python scripts/expansion_dense.py report                          # recall tables

Reviews: the 17 CLEF TAR 2019 Intervention val reviews (scripts/expansion_val.py `reviews()`).
Hypothetical document: one per review and generator, on OpenRouter (provider pinned, no fallbacks, temperature 0),
written from the review's selection criteria only (CLEF criteria XML: types of studies, participants, interventions,
outcome measures; no title, no objectives). No labels or records of the review are used. Generators (GENERATORS):
llama = Llama-3.3-70B-Instruct (CoreWeave fp16), opus = Claude Opus 5.5 (anthropic/claude-opus-5.5-20260921, provider
Anthropic). max_tokens 2048 (Llama outputs 336-505 tokens, unaffected by the cap). Raw responses cached in data/raw/expansion_dense/<gen>/.
Queries:
  hyde-<gen> = hypothetical [title, abstract] through the MedCPT Article Encoder (same encoder as the corpus)
  title  = review title through the MedCPT Query Encoder (max 64 tokens), reference without HyDE
Search: exact dot product against all 39,994,988 baseline embeddings (fp16), restricted to records whose Entrez date
lies in the review's CLEF search range (ED=start-end), top 1,000,000 kept per query (runs/expansion_dense/).
Recall against the CLEF val qrels (abstract and content level; they only cover the Boolean candidate set). Every
include counts, also one outside the date range (CD006715, entry 24) or missing from the baseline.
"""
import argparse, glob, json, os, re, sys, time
from pathlib import Path

import numpy as np
import requests

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "src"), str(ROOT / "scripts")]
import expansion_val as ev  # noqa: E402  (reviews, qrels, date ranges; loads .env via screening)

EMB = ROOT / "data" / "processed" / "pubmed_medcpt"
MODELS = ROOT / "data" / "models"
CACHE = ROOT / "data" / "raw" / "expansion_dense"
RUNOUT = ROOT / "runs" / "expansion_dense"
OUT = ROOT / "results" / "expansion_dense"
REACH = ROOT / "results" / "expansion_val"
GENERATORS = {  # name: OpenRouter request fields (model pinned to a dated version, provider pinned)
    "llama": {"model": "meta-llama/llama-3.3-70b-instruct", "top_p": 1,
              "provider": {"order": ["coreweave/fp16"], "allow_fallbacks": False}},
    "opus": {"model": "anthropic/claude-opus-5.5-20260921",
             "provider": {"order": ["anthropic"], "allow_fallbacks": False}},
}
URL = "https://openrouter.ai/api/v1/chat/completions"
TOPK = 1_000_000
K_GRID = [100, 1_000, 10_000, 100_000, 1_000_000]
SECTIONS = [("TypesofStudies", "Types of studies"),
            ("TypesofParticipants", "Types of participants"), ("TypesofInterventions", "Types of interventions"),
            ("TypesofOutcomeMeasures", "Types of outcome measures")]
PROMPT = """You are helping to search PubMed for studies for a systematic review. Below are the review's selection criteria.

Write the title and abstract of one hypothetical primary study that meets these criteria and would be included in the review. Write it the way a real PubMed abstract is written (about 250 words), with plausible but invented details. Do not mention that the study is hypothetical.

Answer in exactly this format:
Title: <study title>
Abstract: <study abstract>

{criteria}"""


def criteria_text(rid):
    xml = (ev.TAR / "criteria" / f"{rid}.xml").read_text()
    parts = []
    for tag, name in SECTIONS:
        m = re.search(rf"<{tag}>(.*?)</{tag}>", xml, re.S)
        if m and m.group(1).strip():
            parts.append(name + ": " + " ".join(m.group(1).split()))
    return "\n\n".join(parts)


def hyde(rid, gen):
    """Cached chat completion -> {"title", "abstract", "response"}."""
    path = CACHE / gen / f"{rid}.json"
    if path.exists():
        return json.loads(path.read_text())
    messages = [{"role": "user", "content": PROMPT.format(criteria=criteria_text(rid))}]
    body = {**GENERATORS[gen], "messages": messages, "max_tokens": 2048, "temperature": 0, "usage": {"include": True}}
    headers = {"Authorization": f"Bearer {os.environ['OPENROUTER_API_KEY']}"}
    for attempt in range(6):
        r = requests.post(URL, json=body, headers=headers, timeout=300)
        if r.ok and "choices" in r.json():
            resp = r.json()
            break
        time.sleep(5 * (attempt + 1))
    else:
        raise RuntimeError(f"OpenRouter failed for {rid}: {r.status_code} {r.text[:300]}")
    text = resp["choices"][0]["message"]["content"]
    m = re.search(r"Title:\s*(.+?)\s*\n+\s*Abstract:\s*(.+)", text, re.S)
    if not m:
        raise RuntimeError(f"{rid}: unexpected format: {text[:300]}")
    out = {"title": m.group(1).strip(), "abstract": " ".join(m.group(2).split()), "messages": messages,
           "fetched": time.strftime("%F %T"), "response": resp}
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(out, indent=1))
    return out


def cmd_hyde(args):
    rv = ev.reviews()
    for rid, r in rv.items():
        if args.only and rid != args.only:
            continue
        h = hyde(rid, args.gen)
        u = h["response"].get("usage", {})
        print(f"{rid} [{h['response'].get('provider')}, {u.get('prompt_tokens')}+{u.get('completion_tokens')} tok, "
              f"${u.get('cost', 0):.4f}]\n  REVIEW: {r['title']}\n  HYDE:   {h['title']}\n  {h['abstract'][:300]}...\n")


def encode_queries(rv):
    """{name: (rids, matrix)} of fp32 query vectors."""
    import torch
    from transformers import AutoModel, AutoTokenizer
    rids = list(rv)
    out = {}
    with torch.no_grad():
        tok = AutoTokenizer.from_pretrained(MODELS / "MedCPT-Article-Encoder")
        m = AutoModel.from_pretrained(MODELS / "MedCPT-Article-Encoder").cuda().eval()
        for gen in GENERATORS:
            if not all((CACHE / gen / f"{rid}.json").exists() for rid in rids):   # run `hyde --gen` first
                continue
            hs = [hyde(rid, gen) for rid in rids]
            e = tok([[h["title"], h["abstract"]] for h in hs], truncation=True, padding=True, max_length=512,
                    return_tensors="pt").to("cuda")
            out[f"hyde-{gen}"] = m(**e).last_hidden_state[:, 0, :].float()
        tok = AutoTokenizer.from_pretrained(MODELS / "MedCPT-Query-Encoder")
        m = AutoModel.from_pretrained(MODELS / "MedCPT-Query-Encoder").cuda().eval()
        e = tok([rv[rid]["title"] for rid in rids], truncation=True, padding=True, max_length=64,
                return_tensors="pt").to("cuda")
        out["title"] = m(**e).last_hidden_state[:, 0, :].float()
    return rids, out


def cmd_search(args):
    import torch
    rv = ev.reviews()
    rids, qs = encode_queries(rv)
    names = list(qs)
    Q = torch.cat([qs[n] for n in names]).half()                       # (names * reviews) x 768
    lo = torch.tensor([int(rv[r]["ed"][0].replace("-", "")) for r in rids] * len(names), device="cuda")[:, None]
    hi = torch.tensor([int(rv[r]["ed"][1].replace("-", "")) for r in rids] * len(names), device="cuda")[:, None]
    files = sorted(glob.glob(str(EMB / "pubmed26n*.npz")))
    scores, pmids = [], []
    t0 = time.time()
    for i, f in enumerate(files):
        z = np.load(f)
        s = (Q @ torch.from_numpy(z["emb"]).cuda().T).float()
        ent = torch.from_numpy(z["entrez"]).cuda()[None, :]
        s[(ent < lo) | (ent > hi)] = float("-inf")                       # date limit per review
        scores.append(s)
        pmids.append(z["pmid"])
        if i % 200 == 0:
            print(f"{time.strftime('%T')} {i}/{len(files)} files, {time.time() - t0:.0f} s", flush=True)
    S = torch.cat(scores, 1)
    pm = np.concatenate(pmids)
    print(f"queries {names}; scores {tuple(S.shape)}; top {TOPK}", flush=True)
    RUNOUT.mkdir(parents=True, exist_ok=True)
    for qi in range(S.shape[0]):
        name, rid = names[qi // len(rids)], rids[qi % len(rids)]
        n_valid = int(torch.isfinite(S[qi]).sum())
        v, idx = torch.topk(S[qi], min(TOPK, n_valid))
        np.savez(RUNOUT / f"{name}__{rid}.npz", pmid=pm[idx.cpu().numpy()], score=v.cpu().numpy(), n_valid=n_valid)
    print("done", flush=True)


def load_jsonl(path):
    return {r["review"]: r for r in map(json.loads, open(path))}


def cmd_report(args):
    rv = ev.reviews()
    reach, reach2, reach3 = (load_jsonl(REACH / f) for f in ("reach.jsonl", "reach2.jsonl", "reach3.jsonl"))
    budgets = {rid: {"seeds": reach[rid]["seeds"], "hop1": reach[rid]["hop1"], "hop2": reach2[rid]["hop2"],
                     "hop3": round(reach3[rid]["hop3_est"])} for rid in rv}
    graph = {rid: {"seeds": (reach[rid]["seed_R_abs"], reach[rid]["seed_R_content"]),
                   "hop1": (reach[rid]["hop1_R_abs"], reach[rid]["hop1_R_content"]),
                   "hop2": (reach2[rid]["hop2_R_abs"], reach2[rid]["hop2_R_content"]),
                   "hop3": (reach3[rid]["hop3_R_abs"], reach3[rid]["hop3_R_content"])} for rid in rv}
    queries = [n for n in [f"hyde-{g}" for g in GENERATORS] + ["title"] if (RUNOUT / f"{n}__{next(iter(rv))}.npz").exists()]
    rows = []
    for rid, r in rv.items():
        for name in queries:
            z = np.load(RUNOUT / f"{name}__{rid}.npz")
            ranked = [str(p) for p in z["pmid"]]
            pos = {p: i for i, p in enumerate(ranked)}
            row = {"review": rid, "query": name, "n_date_valid": int(z["n_valid"]), "abs": len(r["abs"]),
                   "content": len(r["content"])}
            for level in ("abs", "content"):
                ranks = sorted(pos.get(p, TOPK + 1) for p in r[level])
                row[f"ranks_{level}"] = [x + 1 if x <= TOPK else None for x in ranks]
                for k in K_GRID:
                    row[f"R_{level}@{k}"] = ev.recall({p for p in r[level] if pos.get(p, TOPK) < k}, r[level])
                for b, k in budgets[rid].items():
                    row[f"R_{level}@{b}"] = ev.recall({p for p in r[level] if pos.get(p, TOPK) < k}, r[level])
            rows.append(row)
    OUT.mkdir(parents=True, exist_ok=True)
    with open(OUT / "recall.jsonl", "w") as f:
        for row in rows:
            f.write(json.dumps(row) + "\n")

    def macro(vals):
        vals = [v for v in vals if v is not None]
        return 100 * sum(vals) / len(vals)

    print("Matched budgets (per review, = candidates of LitSense seeds / + hops in FINDINGS entry 24); macro recall abs / content")
    def cell(n, key):
        return f"{macro(row[f'R_abs@{key}'] for row in rows if row['query'] == n):5.1f} / " \
               f"{macro(row[f'R_content@{key}'] for row in rows if row['query'] == n):5.1f}"

    print(f"{'budget':8} {'mean K':>9} | {'graph (entry 24)':>17} | " + " | ".join(f"{'dense ' + n:>13}" for n in queries))
    for b in ("seeds", "hop1", "hop2", "hop3"):
        g = [macro(graph[rid][b][i] for rid in rv) for i in (0, 1)]
        k = np.mean([budgets[rid][b] for rid in rv])
        print(f"{b:8} {k:9.0f} | {g[0]:7.1f} / {g[1]:5.1f} | " + " | ".join(cell(n, b) for n in queries))
    print("\nFixed K; macro recall abs / content")
    for k in K_GRID:
        print(f"K={k:>9,} | " + " | ".join(f"{n} {cell(n, k)}" for n in queries))
    main_q = queries[0]
    print(f"\nPer review, abs recall at matched budgets (graph -> dense {main_q})")
    for rid in rv:
        h = next(row for row in rows if row["review"] == rid and row["query"] == main_q)
        cells = "  ".join(f"{b} {100 * graph[rid][b][0]:3.0f}->{100 * h[f'R_abs@{b}']:3.0f}" for b in budgets[rid])
        print(f"{rid} ({h['abs']:3d} inc, {h['n_date_valid'] / 1e6:4.1f}M in range)  {cells}")


RATES = {"0.8B": (256, 690), "4B": (26, 39)}  # rec/s with abstract, title only (INFERENCE.md; 4B without slot/prefix cache)


def has_abstract_lookup():
    """(sorted pmids, has_abstract) over the whole baseline (reads only the small arrays of each file)."""
    pm, ha = [], []
    for f in sorted(glob.glob(str(EMB / "pubmed26n*.npz"))):
        z = np.load(f)
        pm.append(z["pmid"])
        ha.append(z["has_abstract"])
    pm, ha = np.concatenate(pm), np.concatenate(ha)
    o = np.argsort(pm)
    return pm[o], ha[o]


def cmd_stop(args):
    """Where to stop reading the dense ranking: fixed K vs score thresholds. Every rule's parameter is chosen
    leave-one-review-out: for each review, the cheapest setting (fewest candidates, mean over the other 16) whose macro
    abstract-level recall on the other 16 reaches the target; then applied to the held-out review.
    Rules: K = top K; abs = score >= t; rel = score >= top-1 score - d. Ranked lists are cut at TOPK (1M)."""
    rv = ev.reviews()
    rids = list(rv)
    queries = [n for n in [f"hyde-{g}" for g in GENERATORS] + ["title"] if (RUNOUT / f"{n}__{rids[0]}.npz").exists()]
    pm_sorted, ha_sorted = has_abstract_lookup()
    targets = [0.90, 0.95, 0.99]
    out_rows = []
    for q in queries:
        data = {}
        for rid in rids:
            z = np.load(RUNOUT / f"{q}__{rid}.npz")
            pos = {str(p): i for i, p in enumerate(z["pmid"])}
            gold = np.array([pos.get(p, 10 ** 9) for p in rv[rid]["abs"]])           # 0-based ranks; missing = never
            idx = np.searchsorted(pm_sorted, z["pmid"])
            data[rid] = {"score": z["score"].astype(np.float64), "gold": gold,
                         "cum_abs": np.cumsum(ha_sorted[idx])}                        # records with abstract in top n
        allscores = np.concatenate([d["score"][:: 100] for d in data.values()])
        rules = {"K": np.unique(np.round(np.logspace(1, 6, 400)).astype(int)),
                 "abs": np.quantile(allscores, np.linspace(0, 1, 400)),
                 "rel": np.linspace(0, max(d["score"][0] - d["score"][-1] for d in data.values()), 400)}

        def n_of(rule, p, d):
            s = d["score"]
            if rule == "K":
                return min(int(p), len(s))
            t = p if rule == "abs" else s[0] - p
            return int(np.searchsorted(-s, -t, side="right"))                        # count of scores >= t

        # tables: n[rule][param_i][review], recall likewise
        tab = {}
        for rule, grid in rules.items():
            n = np.array([[n_of(rule, p, data[r]) for r in rids] for p in grid])
            rec = np.array([[(data[r]["gold"] < n[i, j]).mean() for j, r in enumerate(rids)] for i in range(len(grid))])
            tab[rule] = (n, rec)
        for target in targets:
            for rule, grid in rules.items():
                n, rec = tab[rule]
                chosen_n, chosen_rec = [], []
                for j, rid in enumerate(rids):
                    others = [k for k in range(len(rids)) if k != j]
                    ok = rec[:, others].mean(1) >= target
                    i = int(np.argmin(np.where(ok, n[:, others].mean(1), np.inf))) if ok.any() else len(grid) - 1
                    chosen_n.append(int(n[i, j]))
                    chosen_rec.append(float(rec[i, j]))
                t08 = [(data[r]["cum_abs"][m - 1] if m else 0) for r, m in zip(rids, chosen_n)]
                secs = {mdl: [a / ra + (m - a) / rt for a, m in zip(t08, chosen_n)] for mdl, (ra, rt) in RATES.items()}
                row = {"query": q, "target": target, "rule": rule, "macro_recall": float(np.mean(chosen_rec)),
                       "full_recall_reviews": int(sum(x == 1 for x in chosen_rec)), "n_mean": float(np.mean(chosen_n)),
                       "n_median": float(np.median(chosen_n)), "n_min": min(chosen_n), "n_max": max(chosen_n),
                       "n_total": int(sum(chosen_n)), "abstract_share": float(sum(t08) / max(1, sum(chosen_n))),
                       **{f"hours_{mdl}_total": sum(v) / 3600 for mdl, v in secs.items()},
                       **{f"min_{mdl}_mean": np.mean(v) / 60 for mdl, v in secs.items()},
                       **{f"min_{mdl}_max": max(v) / 60 for mdl, v in secs.items()},
                       "per_review": {r: (m, round(x, 3)) for r, m, x in zip(rids, chosen_n, chosen_rec)}}
                out_rows.append(row)
    OUT.mkdir(parents=True, exist_ok=True)
    with open(OUT / "stopping.jsonl", "w") as f:
        for row in out_rows:
            f.write(json.dumps(row) + "\n")
    print("Leave-one-review-out stopping rules (abstract-level recall, macro over 17 held-out reviews).")
    print("Screening time: 0.8B slot model 256 / 690 rec/s (abstract / title only), 4B 26 / 39 rec/s, one GPU.")
    for target in targets:
        print(f"\ntarget {target:.0%}")
        print(f"{'query':11} {'rule':4} | {'recall':>6} {'100%':>4} | {'n mean':>8} {'median':>8} {'min':>7} {'max':>8} | "
              f"{'0.8B mean':>9} {'max':>6} {'all 17':>7} | {'4B mean':>8} {'all 17':>7}")
        for row in out_rows:
            if row["target"] != target:
                continue
            print(f"{row['query']:11} {row['rule']:4} | {100 * row['macro_recall']:6.1f} {row['full_recall_reviews']:4d} | "
                  f"{row['n_mean']:8.0f} {row['n_median']:8.0f} {row['n_min']:7d} {row['n_max']:8d} | "
                  f"{row['min_0.8B_mean']:7.1f} m {row['min_0.8B_max']:4.0f} m {row['hours_0.8B_total']:5.1f} h | "
                  f"{row['min_4B_mean']:6.0f} m {row['hours_4B_total']:5.1f} h")


def cmd_hard(args):
    """Are the includes that dense retrieval ranks lowest also hard for the decision model? Per abstract-level include:
    rank in the hyde-opus list, and the 0.8B slot model's saved val score (expansion_val VAL_SCORES, step 2114, scored on
    the review's Boolean candidate set) against its leave-one-review-out threshold for 95% sensitivity."""
    import pandas as pd
    rv, vs = ev.reviews(), ev.val_scores()
    thr, by = ev.loo_thresholds(0.95)
    rows = []
    for rid, r in rv.items():
        z = np.load(RUNOUT / f"hyde-opus__{rid}.npz")
        pos = {str(p): i + 1 for i, p in enumerate(z["pmid"])}
        allp = np.array([p for p, _ in by[rid]])
        for pm in sorted(r["abs"]):
            p = vs[rid, pm][0]
            rows.append({"review": rid, "pmid": pm, "dense_rank": pos.get(pm), "p": p, "threshold": thr[rid],
                         "kept": bool(p >= thr[rid]), "model_top_pct": float(100 * (allp > p).mean()),
                         "content": pm in r["content"]})
    df = pd.DataFrame(rows)
    OUT.mkdir(parents=True, exist_ok=True)
    df.to_csv(OUT / "hard_includes.csv", index=False)
    d = df.dense_rank.fillna(2_000_000)
    print(f"{len(df)} includes; Spearman(dense rank, P) = {d.rank().corr(df.p.rank()):.3f}")
    for lo, hi in ((0, 1_000), (1_000, 10_000), (10_000, 100_000), (100_000, 10 ** 9)):
        m = (d > lo) & (d <= hi)
        print(f"dense rank ({lo:,}, {hi:,}]: n={m.sum()}, kept by model {100 * df.kept[m].mean():.1f}%, "
              f"median P {df.p[m].median():.3f}")
    print("\nLowest-ranked include per review:")
    for rid, g in df.assign(d=d).sort_values("d").groupby("review"):
        x = g.iloc[-1]
        print(f"{rid} {x.pmid:>9} dense {x.d:>9,.0f}  P {x.p:.3f} (thr {x.threshold:.3f}, top {x.model_top_pct:4.1f}% "
              f"of Boolean set) {'kept' if x.kept else 'MISSED'}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["hyde", "search", "report", "stop", "hard"])
    ap.add_argument("--only")
    ap.add_argument("--gen", choices=list(GENERATORS), default="llama")
    args = ap.parse_args()
    {"hyde": cmd_hyde, "search": cmd_search, "report": cmd_report, "stop": cmd_stop, "hard": cmd_hard}[args.cmd](args)


if __name__ == "__main__":
    main()
