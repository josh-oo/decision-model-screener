"""Search over all of PubMed without a Boolean query (paper, "Screening beyond the Boolean query"): the 20 CLEF TAR 2019
intervention test reviews, in the setting of Subtask 1.

  python -m screener.search download                       PubMed baseline files (54 GB)
  python -m screener.search embed [--shard 0 --shards 2]   PubMed baseline -> MedCPT article embeddings
  python -m screener.search search                         review title -> the 50,000 nearest records per review
  python -m screener.search rows                           their texts -> rows for screener.score_vllm

The query is the review title (MedCPT query encoder). The search is exact (dot product with every record), and only records
that entered PubMed within the date range of the review's own search are eligible. notebooks/4_search.ipynb runs all
steps, scores the candidates and computes the paper's numbers with the functions at the end of this file.

Input: the files pubmed*n*.xml.gz of the PubMed baseline in DATA/raw/pubmed_baseline (README, "Search over all of PubMed").
"""
import argparse
import gzip
import hashlib
import os
import re
import time
import xml.etree.ElementTree as ET
from multiprocessing import Pool
from multiprocessing.pool import ThreadPool

import numpy as np
import pandas as pd
import requests

from . import DATA, RUNS, data, pubmed
from .metrics import ranked
from .prompt import row

BASELINE = DATA / "raw" / "pubmed_baseline"
EMBEDDINGS = DATA / "pubmed_medcpt"          # one .npz per baseline file: emb (fp16), pmid, entrez (YYYYMMDD)
CANDIDATES = DATA / "search"                 # one .npz per review: pmid, score, best first
ARTICLE_ENCODER = ("ncbi/MedCPT-Article-Encoder", "d05a736da4bb84ee4057b7f7999485be6ed85465")
QUERY_ENCODER = ("ncbi/MedCPT-Query-Encoder", "d83a36cc6b8e3a5c5e9d9d6ba156808c1643dcbc")
K = 50_000
REVIEWS = data.TEST["Intervention"]


def load_encoder(repo, revision, **kwargs):
    from transformers import AutoModel, AutoTokenizer
    return (AutoTokenizer.from_pretrained(repo, revision=revision),
            AutoModel.from_pretrained(repo, revision=revision, **kwargs).cuda().eval())


# ---------------------------------------------------------------- download

def fetch_file(name: str, url: str, max_mb_per_s: float = None):
    for attempt in range(5):
        try:
            md5 = requests.get(url + name + ".md5", timeout=120)
            md5.raise_for_status()
            tmp, digest, size, start = BASELINE / (name + ".tmp"), hashlib.md5(), 0, time.monotonic()
            with requests.get(url + name, stream=True, timeout=120) as r, open(tmp, "wb") as f:
                r.raise_for_status()
                for chunk in r.iter_content(1 << 18):
                    f.write(chunk)
                    digest.update(chunk)
                    size += len(chunk)
                    if max_mb_per_s:
                        time.sleep(max(0, size / (max_mb_per_s * 1e6) - (time.monotonic() - start)))
            if digest.hexdigest() in md5.text:
                return os.replace(tmp, BASELINE / name)
        except requests.RequestException:
            pass
        time.sleep(30 * (attempt + 1))
    raise RuntimeError(f"{name}: download failed five times, run the download again")


def download(max_mb_per_s: float = None, connections: int = 8):
    """The PubMed baseline files that are missing in BASELINE, checked against NCBI's MD5 sums. NCBI serves about 0.4 MB/s
    per connection, so several files are fetched at a time; max_mb_per_s limits all connections together."""
    url = "https://ftp.ncbi.nlm.nih.gov/pubmed/baseline/"
    page = requests.get(url, timeout=120)
    page.raise_for_status()
    names = sorted(set(re.findall(r"pubmed\d+n\d+\.xml\.gz(?!\.md5)", page.text)))
    assert names, f"no baseline files listed at {url}"
    BASELINE.mkdir(parents=True, exist_ok=True)
    have = {f.name for f in BASELINE.glob("pubmed*n*.xml.gz")}
    if have and {n[:8] for n in have} != {n[:8] for n in names}:   # pubmed26: never mix the baselines of two years
        return print(f"NCBI now serves {names[0][:8]}; using the {len(have):,} files of {min(have)[:8]} in {BASELINE}")
    with ThreadPool(connections) as pool:
        pool.map(lambda n: fetch_file(n, url, max_mb_per_s and max_mb_per_s / connections),
                 [n for n in names if n not in have], chunksize=1)


# ---------------------------------------------------------------- embed

def joined(el):
    return " ".join("".join(el.itertext()).split()) if el is not None else ""


def entrez_date(article) -> int:
    """Date the record entered PubMed as YYYYMMDD, 0 if missing."""
    dates = {}
    for d in article.findall(".//PubmedData/History/PubMedPubDate"):
        try:
            value = int(d.findtext("Year")) * 10000 + int(d.findtext("Month") or 1) * 100 + int(d.findtext("Day") or 1)
        except (TypeError, ValueError):
            value = 0
        if d.get("PubStatus") == "entrez" or not dates.get(d.get("PubStatus")):
            dates[d.get("PubStatus")] = value
    return dates.get("entrez") or dates.get("pubmed", 0)


def articles(path) -> list:
    """(pmid, title, abstract, entrez date) of every record of a baseline file, in file order."""
    out = []
    for _, el in ET.iterparse(gzip.open(path)):
        if el.tag in ("PubmedArticle", "PubmedBookArticle"):
            title = (joined(el.find(".//ArticleTitle")) or joined(el.find(".//VernacularTitle"))
                     or joined(el.find(".//BookTitle")))
            abstract = " ".join(filter(None, map(joined, el.findall(".//Abstract/AbstractText"))))
            out.append((int(el.findtext(".//PMID")), title, abstract, entrez_date(el)))
            el.clear()
    return out


def embed(shard: int = 0, shards: int = 1, workers: int = 6, max_tokens: int = 65_536):
    """Embeds title and abstract of every record (records without an abstract: the title). Finished files are skipped."""
    import torch
    EMBEDDINGS.mkdir(parents=True, exist_ok=True)
    files = sorted(BASELINE.glob("pubmed*n*.xml.gz"))[shard::shards]
    assert files, f"no baseline files in {BASELINE}"
    todo = [f for f in files if not (EMBEDDINGS / f.name.replace(".xml.gz", ".npz")).exists()]
    tokenizer, encoder = load_encoder(*ARTICLE_ENCODER, dtype=torch.float16)
    with Pool(workers) as pool, torch.inference_mode():
        parsing = [pool.apply_async(articles, (f,)) for f in todo[:workers]]   # at most `workers` files ahead of the GPU
        for i, path in enumerate(todo):
            records = parsing[i].get()
            parsing[i] = None
            if i + workers < len(todo):
                parsing.append(pool.apply_async(articles, (todo[i + workers],)))
            ids = tokenizer([[t, a] if a else t for _, t, a, _ in records], truncation=True, max_length=512)
            length = np.array([len(x) for x in ids["input_ids"]])
            order = np.argsort(length, kind="stable")
            emb = np.zeros((len(records), 768), dtype=np.float16)
            start = 0
            while start < len(order):   # batches of similar length, at most max_tokens with padding
                size = min(1024, len(order) - start)
                while size > 1 and size * length[order[start + size - 1]] > max_tokens:
                    size //= 2
                batch = order[start:start + size]
                x = tokenizer.pad({k: [ids[k][j] for j in batch] for k in ids}, return_tensors="pt").to("cuda")
                emb[batch] = encoder(**x).last_hidden_state[:, 0].cpu().numpy()
                start += size
            assert np.isfinite(emb).all(), path
            out = EMBEDDINGS / path.name.replace(".xml.gz", ".npz")
            tmp = out.with_suffix(".tmp")
            with open(tmp, "wb") as f:
                np.savez(f, emb=emb, pmid=np.array([r[0] for r in records], dtype=np.int64),
                         entrez=np.array([r[3] for r in records], dtype=np.int32))
            os.replace(tmp, out)
            print(f"{i + 1}/{len(todo)} {path.name}: {len(records):,} records", flush=True)


# ---------------------------------------------------------------- search

def topic(review: str):
    """Title and date range (YYYYMMDD) of a review, from its CLEF TAR topic file."""
    text = (data.clef_repo() / "2019-TAR/Task2/Testing/Intervention/topics" / review).read_text()
    (start, end), = set(re.findall(r"\bed\s*=\s*\"?\s*(\d{8})\s*-\s*(\d{8})", text, re.I))
    return re.search(r"Title:\s*(.+)", text)[1].strip(), int(start), int(end)


def nearest(pmids, scores, last):
    """The K best records, `last` being the K-th best score. The products are fp16, so many records tie: lower PMID first."""
    i = np.flatnonzero(scores >= last)
    i = i[np.lexsort((pmids[i], -scores[i]))[:K]]
    return pmids[i], scores[i]


def search():
    import torch
    files = sorted(EMBEDDINGS.glob("*.npz"))
    missing = {f.name.replace(".xml.gz", "") for f in BASELINE.glob("pubmed*n*.xml.gz")} - {f.stem for f in files}
    assert files and not missing, f"{len(missing)} baseline files are not embedded yet"
    titles, start, end = zip(*map(topic, REVIEWS))
    with torch.inference_mode():
        tokenizer, encoder = load_encoder(*QUERY_ENCODER)
        x = tokenizer(list(titles), truncation=True, padding=True, max_length=64, return_tensors="pt").to("cuda")
        query = encoder(**x).last_hidden_state[:, 0].half()
        start, end = (torch.tensor(d, device="cuda")[:, None] for d in (start, end))
        scores, pmids = [], []
        for f in files:
            z = np.load(f)
            s = (query @ torch.from_numpy(z["emb"]).cuda().T).float()
            entrez = torch.from_numpy(z["entrez"]).cuda()[None]
            scores.append(s.masked_fill((entrez < start) | (entrez > end), float("-inf")))
            pmids.append(z["pmid"])
        scores, pmids = torch.cat(scores, 1), np.concatenate(pmids)
        CANDIDATES.mkdir(parents=True, exist_ok=True)
        for review, s in zip(REVIEWS, scores):
            last = torch.topk(s, K).values[-1]
            assert torch.isfinite(last), f"{review}: fewer than {K:,} records in the date range"
            pmid, score = nearest(pmids, s.cpu().numpy(), last.item())
            np.savez(CANDIDATES / f"{review}.npz", pmid=pmid, score=score)
            print(f"{review}: {int(torch.isfinite(s).sum()):,} records in the date range", flush=True)


# ---------------------------------------------------------------- rows

def split(review: str) -> str:
    """Name of the rows and scores of a review's candidates (one split per review)."""
    return f"search_{review}"


def texts(job) -> dict:
    path, wanted = job
    found = pubmed.parse(gzip.open(path).read())
    return {p: found[str(p)] for p in wanted}


def rows(workers: int = 16):
    """Candidates as rows for screener.score_vllm, best first. Same texts, criteria and prompt as the benchmark rows.
    Label 1: Subtask 1 include of the review; label 0: every other candidate, judged or not."""
    candidates = {r: np.load(CANDIDATES / f"{r}.npz")["pmid"].tolist() for r in REVIEWS}
    wanted = set().union(*candidates.values())
    jobs = [(BASELINE / f"{f.stem}.xml.gz", hit) for f in sorted(EMBEDDINGS.glob("*.npz"))
            if (hit := wanted.intersection(np.load(f)["pmid"].tolist()))]
    text = {}
    with Pool(workers) as pool:
        for found in pool.imap_unordered(texts, jobs):
            text.update(found)
    criteria, _ = data.clef2019("test")
    labels = {level: includes(level) for level in ("abstract", "content")}
    for review, pmids in candidates.items():
        meta = [dict(review_id=review, record_id=f"pmid:{p}", label_source="subtask1",
                     label_abstract=int(str(p) in labels["abstract"][review]),
                     label_final=int(str(p) in labels["content"].get(review, ()))) for p in pmids]
        data.write("benchmark", split(review),
                   [row(review, f"pmid:{p}", "abstract", criteria[review], text[p], m["label_abstract"])
                    for p, m in zip(pmids, meta)], meta)


# ---------------------------------------------------------------- results of the paper

def includes(level: str = "abstract") -> dict:
    """{review: PMIDs of all its includes in the Subtask 1 test labels, inside its Boolean search or not}."""
    path = data.clef_repo() / "2019-TAR/Task1/Testing/Intervention/qrels"
    out = {}
    for (review, pmid), y in data.qrels(path / f"task1.test.{dict(abstract='abs').get(level, level)}"
                                               ".intervention.2019.qrels").items():
        if y and review in REVIEWS:
            out.setdefault(review, set()).add(pmid)
    return out


def scores(run: str, name: str) -> pd.DataFrame:
    s = pd.read_json(RUNS / run / f"{name}_scores.jsonl", lines=True)
    return s.assign(pmid=s.record_id.str.removeprefix("pmid:"))


def ranking(pmids, relevant: set) -> dict:
    """Recall in the first k candidates and average precision; every include counts, found by the search or not."""
    rank = np.flatnonzero([p in relevant for p in pmids]) + 1
    return {**{f"R@{k}": 100 * (rank <= k).sum() / len(relevant) for k in (100, 1000, 5000, 50000)},
            "MAP": 100 * (np.arange(1, len(rank) + 1) / rank).sum() / len(relevant)}


def threshold(run: str, target: float = 0.95) -> float:
    """Highest score at which the validation reviews keep, on average, 95% of their abstract-level includes."""
    val = scores(run, "val")
    kept = [np.sort(g.p.values) for _, g in val[val.label_abstract == 1].groupby("review_id")]
    for t in np.unique(np.concatenate(kept))[::-1]:
        if np.mean([(p >= t).mean() for p in kept]) >= target - 1e-12:
            return float(t)


def evaluate(systems: dict):
    """systems: {name: [runs]}, runs scored on val, test and every split(review); the mean of a system's runs is reported.
    Returns three tables of per-review values, one row per system and review:
      ranking     the dense search and its candidates ranked by each model
      selection   candidates above the model's threshold, and the includes among them
      budget      recall after reading 25, 50 or 100% as many records as the Boolean search returned, from the top of the
                  Boolean records, the dense candidates or both"""
    gold = includes()
    order, chosen, budget = [], [], []
    for r in REVIEWS:
        pmids = map(str, np.load(CANDIDATES / f"{r}.npz")["pmid"])
        order.append(dict(system="MedCPT", review_id=r, **ranking(pmids, gold[r])))
    for system, runs in systems.items():
        for run in runs:
            limit, test = threshold(run), scores(run, "test")
            for r in REVIEWS:
                dense, boolean = scores(run, split(r)), test[test.review_id == r]
                key = dict(system=system, review_id=r)
                order.append(key | ranking(ranked(dense).pmid, gold[r]))
                kept = set(dense.pmid[dense.p >= limit])
                chosen.append(key | dict(records=len(kept), includes=len(kept & gold[r]), boolean_records=len(boolean),
                                         boolean_includes=len(gold[r].intersection(boolean.pmid))))
                pools = {"Boolean": boolean, "dense": dense,
                         "union": pd.concat([dense, boolean[~boolean.pmid.isin(dense.pmid)]])}
                for pool, d in pools.items():
                    best = ranked(d).pmid
                    budget.append(key | dict(pool=pool) | {
                        f"R@{share}%": 100 * best[:round(share / 100 * len(boolean))].isin(gold[r]).sum() / len(gold[r])
                        for share in (25, 50, 100)})
    mean = lambda t, by: pd.DataFrame(t).groupby(by, sort=False).mean().reset_index()
    return (mean(order, ["system", "review_id"]), mean(chosen, ["system", "review_id"]),
            mean(budget, ["system", "pool", "review_id"]))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("step", choices=["download", "embed", "search", "rows"])
    ap.add_argument("--shard", type=int, default=0, help="embed: this process's share of the files, for several GPUs")
    ap.add_argument("--shards", type=int, default=1)
    args = ap.parse_args()
    if args.step == "embed":
        embed(args.shard, args.shards)
    else:
        {"download": download, "search": search, "rows": rows}[args.step]()
