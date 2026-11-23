"""Search without a Boolean query on the CLEF TAR 2019 val reviews: LitSense seeds, then expansion through PubMed
similar articles, screened by the causal slot model (FINDINGS entry 21). See paper/NOTES.md, "Experiment: search
without a Boolean query".

  .venv/bin/python scripts/expansion_val.py seeds            # LitSense queries, date filter, seed recall (no GPU)
  .venv/bin/python scripts/expansion_val.py reach            # + 1-hop similar articles of all seeds (no GPU)
  .venv/bin/python scripts/expansion_val.py reach2           # + 2 hops, every 1-hop article expanded (no GPU)
  .venv/bin/python scripts/expansion_val.py reach3           # + 3 hops; recall exact, candidate count sampled (no GPU)
  .venv/bin/python scripts/expansion_val.py check --port P   # vLLM scores vs the saved training-time val scores
  .venv/bin/python scripts/expansion_val.py expand --port P [--wave 50] [--budget 30000] [--t-target 0.95]

Seeds: LitSense 2.0 passages API (top 100 passages per query, 1 request/s), one query each for the review title,
objectives, types of participants and types of interventions (CLEF Task 1 criteria XML); every hit with a PMID.
Date limit: the entry-date range of the review's CLEF Boolean query (ED=start-end), applied to every candidate via
the PubMed Entrez date, so the search only sees what the original search could see.

Expansion: score the seeds; kept = P(include) >= t. Each wave expands the M best-scoring kept articles not yet
expanded (top 50 PubMed similar articles each, date-limited), and scores the new ones. Runs until no kept article is
left to expand or the budget of scored articles is reached; stopping rules (no new kept article for p waves) are
evaluated afterwards on the logged trajectory, since a run with a later stop contains every earlier stop.
t per review: leave-one-review-out threshold for --t-target abstract-level sensitivity, from the saved val scores
of the same model on the other val reviews' CLEF candidate sets (pooled).

Labels: CLEF TAR val qrels (abstract and content level). They only cover the Boolean candidate set; any other
article is unjudged, not a negative. Nothing here uses the labels to steer the search: they are read for metrics only.

Model: runs/OneJev-0.8B__plus-cochrane-train_neg1__slot-causal__lora16__seed1 (trained on SYNERGY+ and Cochrane;
val reviews and their records excluded), merged adapter served by vLLM 0.34 (serve command in the `serve` docstring
below). Records: PubMed title + abstract; no abstract: title only. A record PubMed no longer returns is scored on an
empty title and counted.

Outputs: data/raw/expansion_val/ (LitSense responses, contain text; not committed), results/expansion_val/
(scores, waves, summary).
"""
import argparse, asyncio, json, re, sys, time
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "src"), str(ROOT / "scripts")]
import cochrane_negatives as cn  # noqa: E402  (E-utilities helpers with shared caches in data/raw)
from screening import fetch_pubmed  # noqa: E402

RAW = ROOT / "data" / "raw"
TAR = RAW / "tar2019" / "val"
CACHE = RAW / "expansion_val"
OUT = ROOT / "results" / "expansion_val"
RUN = ROOT / "runs" / "OneJev-0.8B__plus-cochrane-train_neg1__slot-causal__lora16__seed1"
VAL_SCORES = RUN / "val_scores" / "step-002114.jsonl"
DATA = ROOT / "data/processed/onejev/review-criteria__record-title+abstract__label-abstract_else_final__train-neg1__plus-cochrane-train_neg1__slot"
ONEJEV = Path.home() / ".cache/huggingface/hub/models--OmniJev--OneJev-0.8B/snapshots/c02e305b430b56c1e82f9675ba8c293a22646891"
LITSENSE = "https://www.ncbi.nlm.nih.gov/research/litsense2-api/api/passages/"
QUERY_FIELDS = {"title": None, "objectives": "Objectives", "participants": "TypesofParticipants",
                "interventions": "TypesofInterventions"}
MAX_QUERY_CHARS = 1000


def serve():
    """vLLM server for the merged slot model (GPU given by the caller):

    CUDA_DEVICE_ORDER=PCI_BUS_ID CUDA_VISIBLE_DEVICES=1 ~/.venvs/vllm/bin/vllm serve \
        runs/OneJev-0.8B__plus-cochrane-train_neg1__slot-causal__lora16__seed1/merged/adapter \
        --served-model-name slot --port 8419 --dtype bfloat16 --max-model-len 8192 --enable-prefix-caching \
        --mamba-ssm-cache-dtype bfloat16 --max-num-seqs 256 --max-num-batched-tokens 8192 --logprobs-mode processed_logprobs
    """


# ---------------------------------------------------------------- reviews, labels


def reviews():
    """{rid: {"title", "queries", "ed": (start, end), "state", "abs", "content", "boolean"}} for the val reviews
    that are in the val request set (17)."""
    states = {}
    for line in open(DATA / "val.jsonl"):
        r = json.loads(line)
        states.setdefault(r["id"].split("|")[0], r["state"]["review"])
    qrels = {}
    for level in ("abs", "content"):
        for line in open(TAR / f"{level}.qrels"):
            rid, _, pmid, y = line.split()
            d = qrels.setdefault(rid, {"abs": set(), "content": set(), "boolean": set()})
            d["boolean"].add(pmid)
            if int(y) > 0:
                d[level].add(pmid)
    out = {}
    for rid in sorted(states):
        topic = (TAR / "topics" / rid).read_text()
        title = re.search(r"Title:\s*(.+)", topic).group(1).strip()
        m = re.search(r"ed\s*=\s*(\d{8})\s*-\s*(\d{8})", topic, re.I)
        ed = (f"{m.group(1)[:4]}-{m.group(1)[4:6]}-{m.group(1)[6:]}", f"{m.group(2)[:4]}-{m.group(2)[4:6]}-{m.group(2)[6:]}")
        xml = (TAR / "criteria" / f"{rid}.xml").read_text()
        queries = {"title": title}
        for name, tag in QUERY_FIELDS.items():
            if tag:
                m = re.search(rf"<{tag}>(.*?)</{tag}>", xml, re.S)
                if m and m.group(1).strip():
                    queries[name] = re.sub(r"\s+", " ", m.group(1)).strip()[:MAX_QUERY_CHARS]
        out[rid] = {"title": title, "queries": queries, "ed": ed, "state": states[rid], **qrels[rid]}
    return out


# ---------------------------------------------------------------- seeds and graph


def litsense(rid, name, query):
    path = CACHE / "litsense" / f"{rid}__{name}.json"
    if path.exists():
        return json.loads(path.read_text())
    path.parent.mkdir(parents=True, exist_ok=True)
    for attempt in range(6):
        r = requests.get(LITSENSE, params={"query": query, "rerank": "true"}, timeout=120)
        time.sleep(1.1)  # API limit: one request per second
        if r.ok:
            hits = r.json()
            path.write_text(json.dumps({"query": query, "fetched": time.strftime("%F %T"), "hits": hits}))
            return {"query": query, "hits": hits}
        time.sleep(5 * (attempt + 1))
    raise RuntimeError(f"LitSense failed for {rid} {name}: {r.status_code} {r.text[:200]}")


def in_range(pmids, ed):
    """PMIDs whose PubMed Entrez date lies in the review's search range (missing date: excluded and counted)."""
    s = cn.summaries(sorted(set(pmids)))
    return {p for p in pmids if s[p].get("entrez") and ed[0] <= s[p]["entrez"].replace("/", "-")[:10] <= ed[1]}


def seeds(rv):
    out = {}
    for rid, r in rv.items():
        per_query = {}
        for name, q in r["queries"].items():
            hits = litsense(rid, name, q)["hits"]
            per_query[name] = [str(h["pmid"]) for h in hits if h.get("pmid")]
        allp = {p for v in per_query.values() for p in v}
        ok = in_range(allp, r["ed"])
        out[rid] = {"per_query": per_query, "all": sorted(allp), "in_range": sorted(ok)}
    return out


def recall(found, gold):
    return len(found & gold) / len(gold) if gold else None


def cmd_seeds(args, reach=False):
    rv = reviews()
    sd = seeds(rv)
    rows = []
    for rid, r in rv.items():
        s = set(sd[rid]["in_range"])
        row = {"review": rid, "boolean": len(r["boolean"]), "abs": len(r["abs"]), "content": len(r["content"]),
               "seeds_raw": len(sd[rid]["all"]), "seeds": len(s), "seeds_in_boolean": len(s & r["boolean"]),
               "seed_R_abs": recall(s, r["abs"]), "seed_R_content": recall(s, r["content"])}
        for name, v in sd[rid]["per_query"].items():
            row[f"R_abs_{name}"] = recall(set(v) & s, r["abs"])
        if reach:
            nb = cn.neighbors(sorted(s))
            hop1 = in_range({q for p in s for q in nb[p]["links"]}, r["ed"]) | s
            row.update({"hop1": len(hop1), "hop1_in_boolean": len(hop1 & r["boolean"]),
                        "hop1_R_abs": recall(hop1, r["abs"]), "hop1_R_content": recall(hop1, r["content"])})
        rows.append(row)
        print(json.dumps(row), flush=True)
    OUT.mkdir(parents=True, exist_ok=True)
    name = "reach.jsonl" if reach else "seeds.jsonl"
    with open(OUT / name, "w") as f:
        for row in rows:
            f.write(json.dumps(row) + "\n")
    tab(rows, ["seed_R_abs", "seed_R_content"] + (["hop1_R_abs", "hop1_R_content"] if reach else []))


def cmd_reach2(args):
    """Unguided 2 hops: the top 50 similar articles of every date-valid 1-hop article, date-limited (API only).
    Neighbours and dates are fetched once for the union over reviews, then counted per review."""
    rv = reviews()
    sd = seeds(rv)
    hop1 = {}
    for rid, r in rv.items():
        s = set(sd[rid]["in_range"])
        nb = cn.neighbors(sorted(s))
        hop1[rid] = in_range({q for p in s for q in nb[p]["links"]}, r["ed"]) | s
    union1 = sorted(set().union(*hop1.values()))
    print(f"1-hop union: {len(union1)} articles to expand", flush=True)
    nb = cn.neighbors(union1)
    raw2 = {rid: {q for p in h for q in nb[p]["links"]} - h for rid, h in hop1.items()}
    union2 = sorted(set().union(*raw2.values()))
    print(f"2-hop raw union: {len(union2)} articles to date", flush=True)
    summ = cn.summaries(union2)
    rows = []
    for rid, r in rv.items():
        ok = {p for p in raw2[rid] if summ[p].get("entrez")
              and r["ed"][0] <= summ[p]["entrez"].replace("/", "-")[:10] <= r["ed"][1]}
        h2 = hop1[rid] | ok
        row = {"review": rid, "boolean": len(r["boolean"]), "abs": len(r["abs"]), "content": len(r["content"]),
               "seeds": len(sd[rid]["in_range"]), "hop1": len(hop1[rid]), "hop2": len(h2),
               "hop2_in_boolean": len(h2 & r["boolean"]),
               "hop1_R_abs": recall(hop1[rid], r["abs"]), "hop1_R_content": recall(hop1[rid], r["content"]),
               "hop2_R_abs": recall(h2, r["abs"]), "hop2_R_content": recall(h2, r["content"]),
               "boolean_R_hop2_share": len(h2 & r["boolean"]) / len(r["boolean"])}
        rows.append(row)
    OUT.mkdir(parents=True, exist_ok=True)
    with open(OUT / "reach2.jsonl", "w") as f:
        for row in rows:
            f.write(json.dumps(row) + "\n")
    print(f"{'review':10} {'bool':>6} {'abs':>4} {'hop1':>7} {'hop2':>9} {'R1abs':>6} {'R2abs':>6} {'R1cont':>6} {'R2cont':>6}")
    for r in rows:
        print(f"{r['review']:10} {r['boolean']:6} {r['abs']:4} {r['hop1']:7} {r['hop2']:9} {fmt(r['hop1_R_abs']):>6} "
              f"{fmt(r['hop2_R_abs']):>6} {fmt(r['hop1_R_content']):>6} {fmt(r['hop2_R_content']):>6}")
    for c in ("hop1_R_abs", "hop2_R_abs", "hop1_R_content", "hop2_R_content"):
        v = [r[c] for r in rows if r[c] is not None]
        print(f"macro {c}: {sum(v) / len(v):.3f} over {len(v)} reviews")


def hop_sets(rv, sd):
    """{rid: (hop1, hop2)}: date-valid article sets after 1 and 2 unguided hops (from the caches of reach2)."""
    summ = cn.cached(cn.SUMMARY)
    nb = cn.cached(cn.NEIGHBORS)
    ok = lambda p, ed: summ.get(p, {}).get("entrez") and ed[0] <= summ[p]["entrez"].replace("/", "-")[:10] <= ed[1]
    out = {}
    for rid, r in rv.items():
        s = set(sd[rid]["in_range"])
        h1 = {q for p in s for q in nb[p]["links"] if ok(q, r["ed"])} | s
        h2 = {q for p in h1 for q in nb[p]["links"] if ok(q, r["ed"])} | h1
        out[rid] = (h1, h2)
    return out


def cmd_reach3(args, sample=2000):
    """Unguided 3rd hop: similar articles of every date-valid 2-hop article. Recall is exact but not date-filtered (one val
    include, CD006715 PMID 21835638, has an Entrez date before the search range and is counted; FINDINGS entry 24); the number of date-valid
    3-hop candidates is estimated from a random sample of `sample` new articles per review (esummary)."""
    import random
    rv = reviews()
    sd = seeds(rv)
    hs = hop_sets(rv, sd)
    union2 = sorted(set().union(*(h2 for _, h2 in hs.values())))
    print(f"2-hop union: {len(union2)} articles to expand", flush=True)
    nb = cn.neighbors(union2, workers=8)
    rng = random.Random(0)
    rows, samples = [], {}
    for rid, r in rv.items():
        h1, h2 = hs[rid]
        raw3 = {q for p in h2 for q in nb[p]["links"]} - h2
        samples[rid] = rng.sample(sorted(raw3), min(sample, len(raw3)))
        h3 = h2 | raw3
        rows.append({"review": rid, "boolean": len(r["boolean"]), "abs": len(r["abs"]), "content": len(r["content"]),
                     "hop1": len(h1), "hop2": len(h2), "hop3_raw_new": len(raw3),
                     "hop1_R_abs": recall(h1, r["abs"]), "hop2_R_abs": recall(h2, r["abs"]),
                     "hop3_R_abs": recall(h3, r["abs"]), "hop1_R_content": recall(h1, r["content"]),
                     "hop2_R_content": recall(h2, r["content"]), "hop3_R_content": recall(h3, r["content"])})
    summ = cn.summaries(sorted({p for v in samples.values() for p in v}))
    for row in rows:
        smp = samples[row["review"]]
        ed = rv[row["review"]]["ed"]
        rate = sum(bool(summ[p].get("entrez")) and ed[0] <= summ[p]["entrez"].replace("/", "-")[:10] <= ed[1]
                   for p in smp) / len(smp) if smp else 0.0
        row["hop3_date_rate_sample"] = rate
        row["hop3_est"] = round(row["hop2"] + rate * row["hop3_raw_new"])
    with open(OUT / "reach3.jsonl", "w") as f:
        for row in rows:
            f.write(json.dumps(row) + "\n")
    print(f"{'review':10} {'bool':>6} {'abs':>4} {'hop1':>6} {'hop2':>7} {'hop3~':>9} {'R1':>5} {'R2':>5} {'R3':>5} "
          f"{'C1':>5} {'C2':>5} {'C3':>5}")
    for r in rows:
        print(f"{r['review']:10} {r['boolean']:6} {r['abs']:4} {r['hop1']:6} {r['hop2']:7} {r['hop3_est']:9} "
              + " ".join(f"{fmt(r[c]):>5}" for c in ("hop1_R_abs", "hop2_R_abs", "hop3_R_abs",
                                                     "hop1_R_content", "hop2_R_content", "hop3_R_content")))
    for c in ("hop1_R_abs", "hop2_R_abs", "hop3_R_abs", "hop1_R_content", "hop2_R_content", "hop3_R_content"):
        v = [r[c] for r in rows if r[c] is not None]
        print(f"macro {c}: {sum(v) / len(v):.3f} over {len(v)} reviews")
    for c in ("hop1", "hop2", "hop3_est", "boolean"):
        print(f"mean {c} per review: {sum(r[c] for r in rows) / len(rows):,.0f}")


def tab(rows, cols):
    print(f"{'review':10} {'bool':>6} {'abs':>4} {'cont':>4} {'seeds':>6}" + "".join(f" {c:>15}" for c in cols)
          + (f" {'hop1':>7}" if "hop1" in rows[0] else ""))
    for r in rows:
        print(f"{r['review']:10} {r['boolean']:6} {r['abs']:4} {r['content']:4} {r['seeds']:6}"
              + "".join(f" {fmt(r[c]):>15}" for c in cols) + (f" {r['hop1']:7}" if "hop1" in r else ""))
    for c in cols:
        v = [r[c] for r in rows if r[c] is not None]
        print(f"macro {c}: {sum(v) / len(v):.3f} over {len(v)} reviews")


def fmt(x):
    return "-" if x is None else f"{x:.2f}"


# ---------------------------------------------------------------- scoring


class Scorer:
    """Tokenizes like training (OneJev renderer, slot layout) and scores through the vLLM server; caches scores."""

    def __init__(self, port, inflight=256):
        sys.path.insert(0, str(ROOT / "external" / "OneJev"))
        from train import common  # noqa: E402
        import slot_format as sf  # noqa: E402
        self.common, self.sf = common, sf
        self.b = common.load_bundle(str(ONEJEV), load_model=False)
        self.A, self.B = self.b.slot_ids[:2]
        self.port, self.inflight = port, inflight
        self.path = OUT / "scores.jsonl"
        self.cache = {}
        if self.path.exists():
            for line in self.path.open():
                r = json.loads(line)
                self.cache[r["review"], r["pmid"]] = r["p"]

    def ids(self, state, rec):
        row = {"state": self.sf.state(state), "question": {"type": "noul", "instructions": self.sf.question(rec)},
               "target": {"yes": 1.0}}
        ex = self.common.render_example(row, self.b.render_prompt, 0)
        assert ex.labels == ["yes", "no"]
        return self.b.encode(ex.prompt)

    def score(self, rid, state, pmids):
        todo = [p for p in pmids if (rid, p) not in self.cache]
        if todo:
            text = fetch_pubmed(todo)
            recs = []
            for p in todo:
                t = text[p]
                rec = {"title": t.get("title", "")}
                if t.get("abstract"):
                    rec["abstract"] = t["abstract"]
                recs.append(rec)
            probs = asyncio.run(self._post([self.ids(state, r) for r in recs]))
            OUT.mkdir(parents=True, exist_ok=True)
            with self.path.open("a") as f:
                for p, rec, pr in zip(todo, recs, probs):
                    self.cache[rid, p] = pr
                    f.write(json.dumps({"review": rid, "pmid": p, "p": pr, "abstract": "abstract" in rec,
                                        "missing": bool(text[p].get("missing"))}) + "\n")
        return {p: self.cache[rid, p] for p in pmids}

    async def _post(self, prompts):
        import httpx, math
        sem = asyncio.Semaphore(self.inflight)
        async with httpx.AsyncClient(timeout=600, limits=httpx.Limits(max_connections=1024)) as client:
            async def one(ids):
                async with sem:
                    for attempt in range(5):
                        try:
                            res = await client.post(f"http://127.0.0.1:{self.port}/v1/completions", json={
                                "model": "slot", "prompt": ids, "max_tokens": 1, "temperature": 0.0, "logprobs": 2,
                                "allowed_token_ids": [self.A, self.B]})
                            res.raise_for_status()
                            break
                        except httpx.HTTPError:
                            if attempt == 4:
                                raise
                            await asyncio.sleep(2 * (attempt + 1))
                    lp = res.json()["choices"][0]["logprobs"]["top_logprobs"][0]
                    a = self.b.tokenizer.decode([self.A])
                    return math.exp(lp[a]) if a in lp else 0.0
            return await asyncio.gather(*(one(i) for i in prompts))


def val_scores():
    out = {}
    for line in open(VAL_SCORES):
        r = json.loads(line)
        out[r["review_id"], r["record_id"].removeprefix("pmid:")] = (r["p"], r["label_abstract"], r["label_final"])
    return out


def cmd_check(args):
    """vLLM server scores of 300 CLEF records per review (first 3 reviews) vs the saved training-time scores."""
    from scipy.stats import spearmanr
    rv, vs, sc = reviews(), val_scores(), Scorer(args.port)
    a, b = [], []
    for rid in list(rv)[:3]:
        pm = sorted(p for (r, p) in vs if r == rid)[:300]
        got = sc.score(rid, rv[rid]["state"], pm)
        a += [got[p] for p in pm]; b += [vs[rid, p][0] for p in pm]
    rho = spearmanr(a, b).statistic
    print(f"check: n={len(a)} Spearman={rho:.4f} mean|dp|={sum(abs(x - y) for x, y in zip(a, b)) / len(a):.4f}")


# ---------------------------------------------------------------- expansion


def loo_thresholds(target):
    """Per review: the highest threshold with pooled abstract-level sensitivity >= target on the other reviews."""
    vs = val_scores()
    by = {}
    for (rid, _), (p, ya, _) in vs.items():
        by.setdefault(rid, []).append((p, ya))
    out = {}
    for rid in by:
        pos = sorted((p for r, v in by.items() if r != rid for p, y in v if y), reverse=True)
        out[rid] = pos[max(0, int(-(-target * len(pos) // 1)) - 1)]
    return out, by


def cmd_expand(args):
    rv, sd, sc = reviews(), None, Scorer(args.port)
    sd = seeds(rv)
    thr, by = loo_thresholds(args.t_target)
    waves_path = OUT / f"waves__t{args.t_target}__M{args.wave}.jsonl"
    rows = []
    with open(waves_path, "w") as wf:
        for rid, r in rv.items():
            if args.reviews and rid not in args.reviews.split(","):
                continue
            t = thr[rid]
            scored = sc.score(rid, r["state"], sd[rid]["in_range"])
            expanded, wave = set(), 0
            # Boolean set screened by the same model at the same threshold (from the saved val scores)
            bk = {p for (rr, p), v in val_scores().items() if rr == rid and v[0] >= t}

            def log(new_kept):
                kept = {p for p, s in scored.items() if s >= t}
                row = {"review": rid, "t": t, "wave": wave, "scored": len(scored), "kept": len(kept),
                       "new_kept": new_kept, "expanded": len(expanded),
                       "kept_in_boolean": len(kept & r["boolean"]), "kept_outside": len(kept - r["boolean"]),
                       "R_abs_kept": recall(kept, r["abs"]), "R_content_kept": recall(kept, r["content"]),
                       "R_abs_scored": recall(set(scored), r["abs"]), "R_content_scored": recall(set(scored), r["content"]),
                       "boolean": len(r["boolean"]), "boolean_model_kept": len(bk),
                       "boolean_model_R_abs": recall(bk, r["abs"]), "boolean_model_R_content": recall(bk, r["content"])}
                wf.write(json.dumps(row) + "\n"); wf.flush()
                return row

            row = log(sum(s >= t for s in scored.values()))
            print(json.dumps(row), flush=True)
            while True:
                frontier = sorted((p for p, s in scored.items() if s >= t and p not in expanded),
                                  key=lambda p: -scored[p])[:args.wave]
                if not frontier:
                    stop = "frontier empty"; break
                if len(scored) >= args.budget:
                    stop = "budget"; break
                nb = cn.neighbors(frontier)
                expanded |= set(frontier)
                new = in_range({q for p in frontier for q in nb[p]["links"]}, r["ed"]) - set(scored)
                kept_before = sum(s >= t for s in scored.values())
                scored.update(sc.score(rid, r["state"], sorted(new)))
                wave += 1
                row = log(sum(s >= t for s in scored.values()) - kept_before)
                if wave % 10 == 0:
                    print(json.dumps(row), flush=True)
            row["stop"] = stop
            print("END " + json.dumps(row), flush=True)
            rows.append(row)
    print(f"waves written to {waves_path}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["seeds", "reach", "reach2", "reach3", "check", "expand"])
    ap.add_argument("--port", type=int, default=8419)
    ap.add_argument("--wave", type=int, default=50, help="kept articles expanded per wave")
    ap.add_argument("--budget", type=int, default=30000, help="max scored articles per review")
    ap.add_argument("--t-target", type=float, default=0.95)
    ap.add_argument("--reviews", default="", help="comma-separated subset")
    args = ap.parse_args()
    {"seeds": lambda a: cmd_seeds(a), "reach": lambda a: cmd_seeds(a, reach=True), "reach2": cmd_reach2, "reach3": cmd_reach3,
     "check": cmd_check, "expand": cmd_expand}[args.cmd](args)


if __name__ == "__main__":
    main()
