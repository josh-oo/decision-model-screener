"""BM25 baseline for the search without a Boolean query (Section "Screening beyond the Boolean query"): exact BM25 over
all 39,994,988 records of the 2026 PubMed baseline for the 20 CLEF TAR 2019 Intervention test reviews, top K = 50,000,
same date limit and same labels as the dense search (scripts/dense_search.py, scripts/dense_lagopoulos_compare.py).
No model and no API call. Fixed before the run (2026-12-16), test scored once:

- Queries: `title` (review title, the query of BM25 in the main table) and `hyde` (title + abstract of the cached
  Llama-3.3-70B hypothetical study, the query of the dense search: only the retriever differs).
- Record text: title + " " + abstract, tokens = \\w+ of the lowercased text (src/screening.tokens, as in the main table).
- BM25 with k1 = 1.5, b = 0.75 (rank_bm25 defaults, as in the main table); a term repeated in the query counts each
  time (as rank_bm25). idf = ln(1 + (N - df + 0.5) / (df + 0.5)) (Lucene / Elasticsearch): rank_bm25 floors negative
  idf values at 0.25 x the mean idf of the whole vocabulary, which we do not have; this only concerns terms in more
  than half of all records. N, df and the average length are those of the whole baseline (not of the date range).
- Only records whose Entrez date lies in the review's date range are eligible (as the dense search). Ties: lower PMID
  first. No record dropped (no abstract: title only).

No index: `count` reads the baseline once (parallel over files) and stores, per record, its length and the counts of
the query-vocabulary terms (titles, criteria and HyDE texts of the val and test reviews, so that other queries can be
scored later without a second pass); `search` scores from these files.

  .venv/bin/python scripts/bm25_pubmed_search.py count [--workers 48] [--limit 4]
  .venv/bin/python scripts/bm25_pubmed_search.py search
  .venv/bin/python scripts/bm25_pubmed_search.py report
`report` also adds the row MedCPT (title) (scripts/dense_search.py search --query title; FINDINGS 84) and its tests
(results/dense_search/medcpt_title_tests.csv, a separate Holm family).
Outputs: runs/bm25_pubmed/tf/<file>.npz, runs/bm25_pubmed/vocab.json, runs/bm25_pubmed/bm25-<query>__<review>.npz
(pmid, score, n_valid); results/dense_search/bm25_pubmed_per_review.csv, bm25_pubmed_tests.csv, bm25_pubmed.md
"""
import argparse, json, sys, time
from collections import Counter
from multiprocessing import Pool
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "src"), str(ROOT / "scripts"), str(ROOT / "release")]
import dense_search as ds  # noqa: E402  (reviews: titles, date ranges)
import expansion_dense as xd  # noqa: E402  (criteria text, HyDE cache, dense rankings)
import expansion_val as ev  # noqa: E402
from screening import tokens  # noqa: E402

RUN = ROOT / "runs" / "bm25_pubmed"
TF = RUN / "tf"
OUT = ROOT / "results" / "dense_search"
K, K1, B = 50_000, 1.5, 0.75
QUERIES = ("title", "hyde")
T1 = ROOT / "data/raw/clef_tar_2019_task1_official"
KS = (100, 1000, 5000, 50000)


def query_texts(split):
    """{rid: {title, criteria, hyde}}; hyde only if cached (never calls the API)."""
    out = {}
    for rid, r in ds.reviews(split).items():
        ev.TAR = ROOT / "data" / "raw" / "tar2019" / split
        q = {"title": r["title"], "criteria": xd.criteria_text(rid)}
        if (xd.CACHE / ds.GEN / f"{rid}.json").exists():
            h = xd.hyde(rid, ds.GEN)
            q["hyde"] = h["title"] + " " + h["abstract"]
        out[rid] = q
    return out


def load_vocab():
    return {t: i for i, t in enumerate(json.loads((RUN / "vocab.json").read_text()))}


VOCAB = None


def count_file(path):
    from embed_pubmed_medcpt import parse  # same records and fields as the embeddings of the dense search
    out = TF / path.name.replace(".xml.gz", ".npz")
    if out.exists():
        return path.name, 0
    rows = parse(path)
    pmid = np.array([r[0] for r in rows], dtype=np.int64)
    entrez = np.array([r[3] for r in rows], dtype=np.int32)
    dl = np.zeros(len(rows), dtype=np.int32)
    indptr, col, val = [0], [], []
    for i, (_, title, abstract, _, _) in enumerate(rows):
        c = Counter(tokens(title + " " + abstract))
        dl[i] = sum(c.values())
        for t in c.keys() & VOCAB.keys():
            col.append(VOCAB[t])
            val.append(min(c[t], 65535))
        indptr.append(len(col))
    emb = np.load(xd.EMB / out.name)
    assert np.array_equal(emb["pmid"], pmid) and np.array_equal(emb["entrez"], entrez), path.name
    tmp = out.with_suffix(".tmp.npz")
    np.savez(tmp, pmid=pmid, entrez=entrez, dl=dl, indptr=np.array(indptr, dtype=np.int64),
             col=np.array(col, dtype=np.uint16), val=np.array(val, dtype=np.uint16))
    tmp.rename(out)
    return path.name, len(rows)


def cmd_count(args):
    global VOCAB
    TF.mkdir(parents=True, exist_ok=True)
    if not (RUN / "vocab.json").exists():
        terms = set()
        for split in ("val", "test"):
            for q in query_texts(split).values():
                for text in q.values():
                    terms |= set(tokens(text))
        assert len(terms) < 65536
        (RUN / "vocab.json").write_text(json.dumps(sorted(terms)))
    VOCAB = load_vocab()
    files = sorted(ds.BASELINE.glob("pubmed*n*.xml.gz"))[:args.limit]
    print(f"{len(VOCAB):,} vocabulary terms, {len(files)} files", flush=True)
    t0, n = time.time(), 0
    with Pool(args.workers) as pool:
        for i, (name, rows) in enumerate(pool.imap_unordered(count_file, files), 1):
            n += rows
            if i % 50 == 0 or i == len(files):
                print(f"{i}/{len(files)} files, {n:,} records, {time.time() - t0:.0f} s", flush=True)


def cmd_search(args):
    vocab = load_vocab()
    files = sorted(TF.glob("pubmed*.npz"))
    assert len(files) == len(list(ds.BASELINE.glob("pubmed*n*.xml.gz"))), "run `count` on all files first"
    # collection statistics over the whole baseline
    df, n_docs, total_len = np.zeros(len(vocab), dtype=np.int64), 0, 0
    for f in files:
        z = np.load(f)
        df += np.bincount(z["col"], minlength=len(vocab))
        n_docs += len(z["pmid"])
        total_len += int(z["dl"].sum())
    avgdl = total_len / n_docs
    idf = np.log(1 + (n_docs - df + 0.5) / (df + 0.5))
    print(f"{n_docs:,} records, average length {avgdl:.1f} tokens", flush=True)

    rv, texts = ds.reviews("test"), query_texts("test")
    jobs = [(q, rid) for q in QUERIES for rid in rv]
    Q = np.zeros((len(jobs), len(vocab)), dtype=np.float32)   # idf x count of the term in the query
    for j, (q, rid) in enumerate(jobs):
        for t, c in Counter(tokens(texts[rid][q])).items():
            Q[j, vocab[t]] = idf[vocab[t]] * c
    QT = np.ascontiguousarray(Q.T)   # terms x queries
    lo = np.array([int(rv[rid]["ed"][0].replace("-", "")) for _, rid in jobs])
    hi = np.array([int(rv[rid]["ed"][1].replace("-", "")) for _, rid in jobs])
    best = [(np.empty(0, np.float32), np.empty(0, np.int64)) for _ in jobs]   # running top K per query
    thr, n_valid = np.full(len(jobs), -np.inf), np.zeros(len(jobs), dtype=np.int64)
    t0 = time.time()
    for i, f in enumerate(files, 1):
        z = np.load(f)
        tf, dl, indptr = z["val"].astype(np.float32), z["dl"], z["indptr"]
        norm = K1 * (1 - B + B * np.repeat(dl, np.diff(indptr)) / avgdl)
        C = (tf * (K1 + 1) / (tf + norm)).astype(np.float32)[:, None] * QT[z["col"]]   # entries x queries
        S = np.add.reduceat(C, np.minimum(indptr[:-1], len(C) - 1), axis=0)   # sum per record: records x queries
        S[np.diff(indptr) == 0] = 0   # records without any vocabulary term
        ent, pmid = z["entrez"], z["pmid"]
        for j in range(len(jobs)):
            ok = (ent >= lo[j]) & (ent <= hi[j])
            n_valid[j] += ok.sum()
            keep = ok & (S[:, j] >= thr[j]) & (S[:, j] > 0)
            s, p = np.concatenate([best[j][0], S[keep, j]]), np.concatenate([best[j][1], pmid[keep]])
            if len(s) > 4 * K:
                thr[j] = np.partition(s, len(s) - K)[len(s) - K]
                m = s >= thr[j]
                s, p = s[m], p[m]
            best[j] = (s, p)
        if i % 200 == 0 or i == len(files):
            print(f"{i}/{len(files)} files, {time.time() - t0:.0f} s", flush=True)
    for j, (q, rid) in enumerate(jobs):
        s, p = best[j]
        order = np.lexsort((p, -s))[:K]   # score descending, ties: lower PMID first
        np.savez(RUN / f"bm25-{q}__{rid}.npz", pmid=p[order], score=s[order], n_valid=n_valid[j])
        print(f"{q} {rid}: {n_valid[j]:,} records in date range, {len(order):,} kept, top score {s[order][0]:.1f}, "
              f"score at K {s[order][-1]:.2f}", flush=True)


def metrics(ranked, rel):
    """As scripts/dense_lagopoulos_compare.py: every relevant PMID counts in the denominator."""
    hit = np.array([p in rel for p in ranked])
    pos = np.flatnonzero(hit) + 1
    m = {f"R@{k}": (pos <= k).sum() / len(rel) for k in KS}
    m["AP"] = (np.arange(1, len(pos) + 1) / pos).sum() / len(rel)
    m["n_rel"] = len(rel)
    return m


def dense_order(path):
    """First K PMIDs of a stored dense ranking, ties by lower PMID."""
    from screener.search import nearest
    z = np.load(path)
    return [str(p) for p in nearest(z["pmid"], z["score"], z["score"][K - 1])[0]]


def cmd_report(args):
    import pandas as pd
    from screener.metrics import holm, randomization_p
    rv = ds.reviews("test")
    rows = []
    for name in ("abs", "content"):
        q = pd.read_csv(T1 / f"task1.test.{name}.intervention.2019.qrels", sep=r"\s+", header=None,
                        names=["topic", "it", "pmid", "rel"], dtype=str)
        rel = q[q.rel == "1"].groupby("topic").pmid.apply(set).to_dict()
        for rid in rv:
            if rid not in rel:
                continue
            dense = dense_order(xd.RUNOUT / f"{ds.QUERY}__{rid}.npz")
            orders = {"Dense search (MedCPT, HyDE)": dense}
            for qn in QUERIES:
                orders[f"BM25 ({qn})"] = [str(p) for p in np.load(RUN / f"bm25-{qn}__{rid}.npz")["pmid"]]
            if (xd.RUNOUT / f"title__{rid}.npz").exists():  # scripts/dense_search.py search --query title
                orders["MedCPT (title)"] = dense_order(xd.RUNOUT / f"title__{rid}.npz")
            for system, ranked in orders.items():
                r = dict(labels=f"CLEF {name}", system=system, review=rid, n_list=len(ranked),
                         **metrics(ranked, rel[rid]))
                r["pool_in_dense"] = len(set(ranked) & set(dense)) / len(ranked)
                r["R_union_with_dense"] = len((set(ranked) | set(dense)) & rel[rid]) / len(rel[rid])
                rows.append(r)
    df = pd.DataFrame(rows)
    # the dense rows must reproduce results/dense_search/lagopoulos_per_review.csv (ranking MedCPT)
    old = pd.read_csv(OUT / "lagopoulos_per_review.csv").query("ranking == 'MedCPT'").set_index(["labels", "review"])
    new = df[df.system.str.startswith("Dense")].set_index(["labels", "review"])
    assert np.allclose(new["AP"], old.loc[new.index, "AP"]) and np.allclose(new["R@1000"], old.loc[new.index, "R@1000"])
    df.to_csv(OUT / "bm25_pubmed_per_review.csv", index=False)

    cols = [f"R@{k}" for k in KS] + ["AP"]
    mean = df.groupby(["labels", "system"])[cols + ["pool_in_dense", "R_union_with_dense"]].mean().mul(100).round(1)
    mean["n"] = df.groupby(["labels", "system"]).review.nunique()
    tests = []
    for labels in ("CLEF abs", "CLEF content"):
        d = df[df.labels == labels].set_index(["system", "review"])
        for qn in QUERIES:
            for metric in cols:
                dd = (d.loc[f"BM25 ({qn})"][metric] - d.loc["Dense search (MedCPT, HyDE)"][metric]).values * 100
                ci = np.percentile(np.random.default_rng(0).choice(dd, (10_000, len(dd))).mean(1), [2.5, 97.5])
                tests.append(dict(labels=labels, system=f"BM25 ({qn})", metric=metric, n=len(dd), diff=dd.mean(),
                                  ci_low=ci[0], ci_high=ci[1], bm25_better=f"{(dd > 0).sum()}/{len(dd)}",
                                  p=randomization_p(dd)))
    tests = pd.DataFrame(tests)
    tests["p_holm"] = holm(tests.p)
    tests.to_csv(OUT / "bm25_pubmed_tests.csv", index=False)
    # MedCPT with the review title as query (FINDINGS 84): its own family of tests, so that the BM25 tests above stay
    # as reported. a minus b; one factor each: the query (title -> HyDE) and the retriever (BM25 -> MedCPT, title).
    extra = []
    if (df.system == "MedCPT (title)").any():
        for labels in ("CLEF abs", "CLEF content"):
            d = df[df.labels == labels].set_index(["system", "review"])
            for a, b in (("MedCPT (title)", "Dense search (MedCPT, HyDE)"), ("MedCPT (title)", "BM25 (title)")):
                for metric in cols:
                    dd = (d.loc[a][metric] - d.loc[b][metric]).values * 100
                    ci = np.percentile(np.random.default_rng(0).choice(dd, (10_000, len(dd))).mean(1), [2.5, 97.5])
                    extra.append(dict(labels=labels, a=a, b=b, metric=metric, n=len(dd), diff=dd.mean(), ci_low=ci[0],
                                      ci_high=ci[1], a_better=f"{(dd > 0).sum()}/{len(dd)}", p=randomization_p(dd)))
        extra = pd.DataFrame(extra)
        extra["p_holm"] = holm(extra.p)
        extra.to_csv(OUT / "medcpt_title_tests.csv", index=False)
    L = ["# BM25 over all of PubMed against the dense search (20 intervention test reviews, top 50,000 each)", "",
         "CLEF TAR 2019 Subtask 1 labels (positives only; every include counts in the denominator). Macro over reviews, "
         "in %. R@50000 = share of the includes among the candidates. pool_in_dense: share of the system's candidates "
         "that are also dense candidates. R_union_with_dense: includes among the union of both candidate sets.", "",
         mean.to_markdown(), "",
         "## BM25 minus dense search (points; 95% bootstrap CI over reviews, paired randomization test, Holm over the "
         f"{len(tests)} tests)", "", tests.round(3).to_markdown(index=False)]
    if len(extra):
        L += ["", f"## MedCPT (title) minus a second system (as above; Holm over these {len(extra)} tests)", "",
              extra.round(3).to_markdown(index=False)]
    (OUT / "bm25_pubmed.md").write_text("\n".join(L) + "\n")
    print("\n".join(L))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["count", "search", "report"])
    ap.add_argument("--workers", type=int, default=48)
    ap.add_argument("--limit", type=int, default=None, help="count: only the first files (pilot)")
    args = ap.parse_args()
    {"count": cmd_count, "search": cmd_search, "report": cmd_report}[args.cmd](args)


if __name__ == "__main__":
    main()
