"""Search without a Boolean query on the 17 val and 20 test CLEF TAR 2019 Intervention reviews (paper/NOTES.md,
"Experiment: search without a Boolean query"; frozen 2026-11-28): HyDE by Llama-3.3-70B from the selection criteria ->
MedCPT exact search over our PubMed baseline embeddings, date-limited -> top K = 50,000 -> 0.8B screening (vLLM,
scripts/score_vllm.py unchanged) -> reading cutoff fitted on val (`report`).

  .venv/bin/python scripts/dense_search.py hyde              # Llama HyDE for the test reviews (val cached, entry 30)
  CUDA_VISIBLE_DEVICES=1 .venv/bin/python scripts/dense_search.py search   # test rankings (val exist, entry 30)
  .venv/bin/python scripts/dense_search.py rows              # top-K texts from the baseline XML -> benchmark rows
  CUDA_VISIBLE_DEVICES=1 .venv/bin/python scripts/dense_search.py search --query title   # MedCPT (title), FINDINGS 84
  (score: runs/dense-search.sh)
  .venv/bin/python scripts/dense_search.py report

Rows: data/dense/rows/benchmark/dense_<split>_<review>.jsonl (+ .meta.jsonl), one split per review so the scorer renders
50k prompts at a time. Same row builder (release/screener/prompt.row) and criteria string as the benchmark rows; record
text from the local baseline XML (src/screening.parse_pubmed_xml, the E-utilities format; checked against the benchmark
rows below). Meta: label_abstract / label_final from the CLEF qrels for records in the Boolean set, -1 for unjudged
records outside it; dense_rank, dense_score, in_boolean. No record dropped (no abstract: title only).
"""
import argparse, glob, gzip, json, os, re, sys
from multiprocessing import Pool
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "src"), str(ROOT / "scripts"), str(ROOT / "release")]
import expansion_dense as xd  # noqa: E402
import expansion_val as ev  # noqa: E402
from screening import parse_pubmed_xml  # noqa: E402
from screener.prompt import row  # noqa: E402

# DENSE_QUERY=title: candidates of the title query (review title through the MedCPT Query Encoder; FINDINGS 84, 85) for
# `rows`, in data/dense_title/. The default is the frozen HyDE query.
QUERY, GEN = os.environ.get("DENSE_QUERY", "hyde-llama"), "llama"
# K = 50,000 is the frozen setting. DENSE_K=100000 builds rows for the pre-declared robustness row (9B, test, 2026-11-29)
# in data/dense_k100000/; DENSE_SPLITS limits the rows build (e.g. "test").
K = int(os.environ.get("DENSE_K", 50_000))
SPLITS = ("val", "test")
ROW_SPLITS = tuple(os.environ.get("DENSE_SPLITS", "val test").split())
BASELINE = ROOT / "data" / "raw" / "pubmed_baseline"
DENSE = ROOT / "data" / (("dense" if QUERY == "hyde-llama" else f"dense_{QUERY}") if K == 50_000 else f"dense_k{K}")
ROWS = DENSE / "rows" / "benchmark"
BENCH = ROOT / "data" / "release" / "rows" / "benchmark"
OUT = ROOT / "results" / "dense_search"
# DENSE_SET=cont: the continued-adapter models (recipe 2026-11-29; runs/dense-cont.sh, runs/dense-9b-cont.sh) instead of
# the merge + new adapter models of entry 43. Outputs then get the suffix _cont; the default reproduces the old files.
SET = os.environ.get("DENSE_SET", "")
TAG = f"_{SET}" if SET else ""
RUN9 = f"9B_cochrane_lr0.0001_dta{TAG}_seed1"
DENSE9 = "vllm_dense" if SET else "vllm_dense100k"  # the old 9B scored the top 100k, the new one the top 50k


def run08(seed):
    return f"0.8B_cochrane_lr0.0001_dta{TAG}_seed{seed}"


def out(name):
    """Output path in results/dense_search/ with the model-set suffix."""
    return OUT / f"{Path(name).stem}{TAG}{Path(name).suffix}"


def reviews(split):
    """{rid: {title, ed, abs, content, boolean, criteria}} for the reviews of the benchmark split (17 val, 20 test)."""
    tar = ROOT / "data" / "raw" / "tar2019" / split
    crit = {}
    for line in open(BENCH / f"{split}.jsonl"):
        r = json.loads(line)
        crit.setdefault(r["id"].split("|")[0], r["state"]["review"]["criteria"])
    qrels = {}
    for level in ("abs", "content"):
        for line in open(tar / f"{level}.qrels"):
            rid, _, pmid, y = line.split()
            d = qrels.setdefault(rid, {"abs": set(), "content": set(), "boolean": set()})
            d["boolean"].add(pmid)
            if int(y) > 0:
                d[level].add(pmid)
    out = {}
    for rid in sorted(crit):
        topic = (tar / "topics" / rid).read_text()
        eds = set(re.findall(r"\bed\s*=\s*\"?\s*(\d{8})\s*-\s*(\d{8})", topic, re.I))
        assert len(eds) == 1, f"{rid}: {eds}"
        (a, b), = eds
        out[rid] = {"title": re.search(r"Title:\s*(.+)", topic).group(1).strip(),
                    "ed": (f"{a[:4]}-{a[4:6]}-{a[6:]}", f"{b[:4]}-{b[4:6]}-{b[6:]}"), "criteria": crit[rid],
                    **qrels[rid]}
    return out


def hyde_doc(split, rid):
    ev.TAR = ROOT / "data" / "raw" / "tar2019" / split   # criteria_text reads the CLEF criteria XML of this split
    return xd.hyde(rid, GEN)


def cmd_hyde(args):
    for rid in reviews("test"):
        h = hyde_doc("test", rid)
        u = h["response"].get("usage", {})
        print(f"{rid} [{h['response'].get('provider')}, {u.get('prompt_tokens')}+{u.get('completion_tokens')} tok, "
              f"${u.get('cost', 0):.4f}] {h['title']}", flush=True)


def cmd_search(args):
    """Same search as expansion_dense.py `search` (exact fp16 dot product, Entrez-date limit, top 1M kept)."""
    import torch
    from transformers import AutoModel, AutoTokenizer
    rv = reviews("test")
    rids = list(rv)
    name = "title" if args.query == "title" else "hyde-llama"
    assert not (xd.RUNOUT / f"{name}__{rids[0]}.npz").exists(), f"{name} rankings of the test reviews exist"
    with torch.no_grad():
        if args.query == "title":  # review title through the MedCPT Query Encoder, as `title` on val (entry 30)
            tok = AutoTokenizer.from_pretrained(xd.MODELS / "MedCPT-Query-Encoder")
            m = AutoModel.from_pretrained(xd.MODELS / "MedCPT-Query-Encoder").cuda().eval()
            e = tok([rv[rid]["title"] for rid in rids], truncation=True, padding=True, max_length=64,
                    return_tensors="pt").to("cuda")
        else:
            tok = AutoTokenizer.from_pretrained(xd.MODELS / "MedCPT-Article-Encoder")
            m = AutoModel.from_pretrained(xd.MODELS / "MedCPT-Article-Encoder").cuda().eval()
            hs = [hyde_doc("test", rid) for rid in rids]
            e = tok([[h["title"], h["abstract"]] for h in hs], truncation=True, padding=True, max_length=512,
                    return_tensors="pt").to("cuda")
        Q = m(**e).last_hidden_state[:, 0, :].half()
        lo = torch.tensor([int(rv[r]["ed"][0].replace("-", "")) for r in rids], device="cuda")[:, None]
        hi = torch.tensor([int(rv[r]["ed"][1].replace("-", "")) for r in rids], device="cuda")[:, None]
        scores, pmids = [], []
        for f in sorted(glob.glob(str(xd.EMB / "pubmed26n*.npz"))):
            z = np.load(f)
            s = (Q @ torch.from_numpy(z["emb"]).cuda().T).float()
            ent = torch.from_numpy(z["entrez"]).cuda()[None, :]
            s[(ent < lo) | (ent > hi)] = float("-inf")
            scores.append(s)
            pmids.append(z["pmid"])
        S, pm = torch.cat(scores, 1), np.concatenate(pmids)
        for qi, rid in enumerate(rids):
            n_valid = int(torch.isfinite(S[qi]).sum())
            v, idx = torch.topk(S[qi], min(xd.TOPK, n_valid))
            np.savez(xd.RUNOUT / f"{name}__{rid}.npz", pmid=pm[idx.cpu().numpy()], score=v.cpu().numpy(),
                     n_valid=n_valid)
            print(f"{rid}: {n_valid:,} records in date range, top-1 score {float(v[0]):.2f}", flush=True)


def parse(job):
    name, wanted = job
    found = parse_pubmed_xml(gzip.open(BASELINE / name).read())
    return {p: found[p] for p in wanted}


def cmd_rows(args):
    rvs = {s: reviews(s) for s in ROW_SPLITS}
    top = {}
    for s, rv in rvs.items():
        for rid in rv:
            z = np.load(xd.RUNOUT / f"{QUERY}__{rid}.npz")
            top[s, rid] = ([str(p) for p in z["pmid"][:K]], z["score"][:K])
    want = {p for pm, _ in top.values() for p in pm}
    jobs = []
    for f in sorted(glob.glob(str(xd.EMB / "pubmed26n*.npz"))):
        hit = [str(p) for p in np.load(f)["pmid"] if str(p) in want]
        if hit:
            jobs.append((Path(f).name.replace(".npz", ".xml.gz"), hit))
    print(f"{len(want):,} PMIDs in {len(jobs)} baseline files", flush=True)
    text = {}
    with Pool(48) as pool:
        for i, d in enumerate(pool.imap_unordered(parse, jobs)):
            text.update(d)
            if i % 100 == 0:
                print(f"  parsed {i}/{len(jobs)}", flush=True)
    assert want <= set(text), f"{len(want - set(text))} PMIDs without text"
    bench = {}
    for s in ROW_SPLITS:
        bench.update({json.loads(l)["id"]: l.strip() for l in open(BENCH / f"{s}.jsonl")})
    ROWS.mkdir(parents=True, exist_ok=True)
    same = diff = 0
    for (s, rid), (pm, sc) in top.items():
        r = rvs[s][rid]
        with open(ROWS / f"dense_{s}_{rid}.jsonl", "w") as fr, open(ROWS / f"dense_{s}_{rid}.meta.jsonl", "w") as fm:
            for i, (p, x) in enumerate(zip(pm, sc)):
                inb = p in r["boolean"]
                y_abs = int(p in r["abs"]) if inb else -1
                y_con = int(p in r["content"]) if inb else -1
                rw = row(rid, f"pmid:{p}", "abstract", r["criteria"], text[p], max(y_abs, 0))
                line = json.dumps(rw, ensure_ascii=False)
                if inb and rw["id"] in bench:
                    b = json.loads(bench[rw["id"]])
                    same += b["question"] == rw["question"] and b["state"] == rw["state"]
                    diff += not (b["question"] == rw["question"] and b["state"] == rw["state"])
                fr.write(line + "\n")
                fm.write(json.dumps({"review_id": rid, "record_id": f"pmid:{p}", "label_source": "abstract",
                                     "label_abstract": y_abs, "label_final": y_con, "dense_rank": i + 1,
                                     "dense_score": round(float(x), 4), "in_boolean": inb}) + "\n")
        n_abs = sum(bool(text[p]["abstract"]) for p in pm)
        print(f"{s} {rid}: {len(pm):,} rows ({n_abs:,} with abstract), {sum(p in r['boolean'] for p in pm):,} of "
              f"{len(r['boolean']):,} Boolean records, {sum(p in r['abs'] for p in pm)} of {len(r['abs'])} abs includes",
              flush=True)
    print(f"check vs benchmark rows (Boolean records in the top K): {same:,} identical prompts, {diff:,} differ")


RUNS = ROOT / "runs" / "final"
SEEDS = (1, 2, 3)
TARGETS = (0.90, 0.95)


from threshold_rule import macro_threshold  # noqa: E402  (replaces the pooled fit_threshold, 2026-12-09)


def fit_threshold(includes_p, target):
    """Highest threshold with pooled abstract-level sensitivity >= target (expansion_val.loo_thresholds); includes
    the search did not retrieve enter as -inf (never kept)."""
    pos = sorted(includes_p, reverse=True)
    return pos[max(0, int(-(-target * len(pos) // 1)) - 1)]


def reads_for(order_labels, n_inc, share):
    """Records read in model order until `share` of the review's n_inc includes are found (None if never)."""
    need = int(-(-share * n_inc // 1))
    hit = np.cumsum(order_labels)
    i = np.searchsorted(hit, need)
    return int(i + 1) if i < len(hit) else None


def cmd_report(args):
    import pandas as pd
    rvs = {s: reviews(s) for s in SPLITS}
    rows = []
    for seed in SEEDS:
        run = RUNS / run08(seed)
        dense, boolean = {}, {}
        for s, rv in rvs.items():
            bs = pd.read_json(run / "vllm" / f"{s}_scores.jsonl", lines=True)
            for rid in rv:
                f = run / "vllm_dense" / f"dense_{s}_{rid}_scores.jsonl"
                if not f.exists():
                    break
                d = pd.read_json(f, lines=True)
                d["pmid"] = d.record_id.str.removeprefix("pmid:")
                dense[s, rid] = d
                b = bs[bs.review_id == rid].copy()
                b["pmid"] = b.record_id.str.removeprefix("pmid:")
                boolean[s, rid] = b
        if len(dense) < sum(len(rv) for rv in rvs.values()):
            print(f"seed {seed}: {len(dense)} of 37 reviews scored, skipped")
            continue

        def inc_p(s, rid, frame):  # P of every abstract-level include of the review, -inf if not in the frame
            got = dict(zip(frame.pmid, frame.p))
            return [got.get(p, -np.inf) for p in rvs[s][rid]["abs"]]

        for target in TARGETS:
            fitted = {}
            for setting, frames in (("dense", dense), ("boolean", boolean)):
                val = {rid: inc_p("val", rid, frames["val", rid]) for rid in rvs["val"]}
                for rid in rvs["val"]:  # LORO on val
                    fitted[setting, "val", rid] = macro_threshold([v for r, v in val.items() if r != rid], target)
                t_all = macro_threshold(list(val.values()), target)  # macro rule (paper/NOTES.md 2026-12-09)
                for rid in rvs["test"]:  # all 17 val reviews, applied once on test
                    fitted[setting, "test", rid] = t_all
            for (s, rid), d in dense.items():
                r, b = rvs[s][rid], boolean[s, rid]
                t, tb = fitted["dense", s, rid], fitted["boolean", s, rid]
                kept, kb = d[d.p >= t], b[b.p >= tb]
                od = d.sort_values("p", ascending=False)
                ob = b.sort_values("p", ascending=False)
                yd = od.pmid.isin(r["abs"]).to_numpy()
                yj = od[od.in_boolean].pmid.isin(r["abs"]).to_numpy()
                yb = ob.pmid.isin(r["abs"]).to_numpy()
                n_abs, n_con = len(r["abs"]), len(r["content"])
                rows.append({
                    "seed": seed, "target": target, "split": s, "review": rid, "includes_abs": n_abs,
                    "includes_content": n_con, "boolean_records": len(r["boolean"]),
                    "retrieved_abs": d.pmid.isin(r["abs"]).sum() / n_abs if n_abs else np.nan,
                    "retrieved_content": d.pmid.isin(r["content"]).sum() / n_con if n_con else np.nan,
                    "t_dense": t, "kept_dense": len(kept), "kept_dense_unjudged": int((~kept.in_boolean).sum()),
                    "sens_abs_dense": kept.pmid.isin(r["abs"]).sum() / n_abs if n_abs else np.nan,
                    "sens_content_dense": kept.pmid.isin(r["content"]).sum() / n_con if n_con else np.nan,
                    "t_boolean": tb, "kept_boolean": len(kb),
                    "sens_abs_boolean": kb.pmid.isin(r["abs"]).sum() / n_abs if n_abs else np.nan,
                    "sens_content_boolean": kb.pmid.isin(r["content"]).sum() / n_con if n_con else np.nan,
                    "reads95_dense": reads_for(yd, n_abs, 0.95) if n_abs else None,
                    "reads95_dense_judged": reads_for(yj, n_abs, 0.95) if n_abs else None,
                    "reads95_boolean": reads_for(yb, n_abs, 0.95) if n_abs else None,
                })
    if not rows:
        return
    df = pd.DataFrame(rows)
    OUT.mkdir(parents=True, exist_ok=True)
    df.to_csv(out("per_review.csv"), index=False)
    cols = ["retrieved_abs", "retrieved_content", "sens_abs_dense", "sens_content_dense", "kept_dense",
            "kept_dense_unjudged", "sens_abs_boolean", "sens_content_boolean", "kept_boolean", "boolean_records"]
    has_inc = df[df.includes_abs > 0]
    macro = has_inc.groupby(["target", "split", "seed"])[cols].mean()
    lines = [f"# Search without a Boolean query: Llama HyDE -> MedCPT top {K:,} -> 0.8B (seeds {SEEDS}){TAG}", "",
             "Macro over reviews with an abstract-level include, mean over seeds (min-max over seeds in "
             "per_review.csv). Sensitivity against the CLEF qrels (Boolean set only; unjudged = not relevant). "
             "Threshold: highest P with pooled abstract-level sensitivity >= target on val (LORO on val, all 17 "
             "val reviews for test), fitted separately for the dense and the Boolean setting.", ""]
    for (target, split), g in macro.groupby(level=["target", "split"]):
        m = g.mean()
        lines.append(f"## {split}, target {target:.0%} ({g.index.get_level_values('seed').nunique()} seeds)")
        lines.append("")
        lines.append("| | Dense (top 50k) | Boolean set |")
        lines.append("|---|---|---|")
        lines.append(f"| Retrieved includes, abs / content | {100 * m.retrieved_abs:.1f} / {100 * m.retrieved_content:.1f}"
                     f" | 100 / 100 |")
        lines.append(f"| Sensitivity at threshold, abs / content | {100 * m.sens_abs_dense:.1f} / "
                     f"{100 * m.sens_content_dense:.1f} | {100 * m.sens_abs_boolean:.1f} / {100 * m.sens_content_boolean:.1f} |")
        lines.append(f"| Records kept per review (mean) | {m.kept_dense:,.0f} ({m.kept_dense_unjudged:,.0f} unjudged) | "
                     f"{m.kept_boolean:,.0f} of {m.boolean_records:,.0f} |")
        sub = has_inc[(has_inc.target == target) & (has_inc.split == split)]
        med = sub.groupby("seed")[["reads95_dense", "reads95_dense_judged", "reads95_boolean"]].median().mean()
        lines.append(f"| Reads for 95% abs recall, median over reviews | {med.reads95_dense:,.0f} (judged only "
                     f"{med.reads95_dense_judged:,.0f}) | {med.reads95_boolean:,.0f} |")
        lines.append("")
    (out("report.md")).write_text("\n".join(lines) + "\n")
    print("\n".join(lines))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["hyde", "search", "rows", "report"])
    ap.add_argument("--query", choices=["hyde", "title"], default="hyde",
                    help="search: title = review title through the MedCPT Query Encoder (reference without HyDE)")
    args = ap.parse_args()
    {"hyde": cmd_hyde, "search": cmd_search, "rows": cmd_rows, "report": cmd_report}[args.cmd](args)


if __name__ == "__main__":
    main()
