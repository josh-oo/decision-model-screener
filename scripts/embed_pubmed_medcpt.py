"""Embed the PubMed annual baseline with the MedCPT Article Encoder (Jin et al. 2023) for exact dense retrieval.

- Input: data/raw/pubmed_baseline/pubmed26nXXXX.xml.gz (runs/download-pubmed-baseline.sh).
- Model: data/models/MedCPT-Article-Encoder (pinned revision in its REVISION file, runs/download-medcpt.sh).
- Article = [title, abstract] pair, max 512 tokens, [CLS] embedding (model card usage, as scripts/medcpt_rerank.py).
  Missing abstract: embedded on the title alone. Never dropped (PubmedArticle and PubmedBookArticle).
- Inference in fp16; embeddings stored as fp16.

Output per baseline file in data/processed/pubmed_medcpt/ (written atomically, so re-running skips finished files):
  <name>.npz with emb (n x 768 float16), pmid (int64), entrez (int32 YYYYMMDD, date the record entered PubMed,
  0 if missing), pubyear (int16, 0 if missing), has_abstract (bool), n_tokens (int16).
Rows follow the order of the XML file. In the 2026 baseline every PMID occurs once (checked 2026-11-24: 39,994,988
rows, all unique); records added after the baseline (daily update files) are not included.

    CUDA_VISIBLE_DEVICES=0 .venv/bin/python scripts/embed_pubmed_medcpt.py --shard 0 --nshards 2
"""
import argparse, gzip, os, re, time

os.environ["TOKENIZERS_PARALLELISM"] = "false"  # one thread per worker; the pool gives the parallelism
import xml.etree.ElementTree as ET
from multiprocessing import Pool
from pathlib import Path

import numpy as np
import torch
from transformers import AutoModel, AutoTokenizer

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "data" / "raw" / "pubmed_baseline"
OUT = ROOT / "data" / "processed" / "pubmed_medcpt"
MODEL = ROOT / "data" / "models" / "MedCPT-Article-Encoder"

tok = None


def text(el):
    return " ".join("".join(el.itertext()).split()) if el is not None else ""


def date_int(d):
    try:
        return int(d.findtext("Year")) * 10000 + int(d.findtext("Month") or 1) * 100 + int(d.findtext("Day") or 1)
    except (TypeError, ValueError):
        return 0


def parse(path):
    """One record per PubmedArticle / PubmedBookArticle, in file order."""
    rows = []
    for _, el in ET.iterparse(gzip.open(path)):
        if el.tag not in ("PubmedArticle", "PubmedBookArticle"):
            continue
        pmid = int(el.findtext(".//PMID"))
        title = text(el.find(".//ArticleTitle")) or text(el.find(".//VernacularTitle")) or text(el.find(".//BookTitle"))
        abstract = " ".join(t for t in (text(a) for a in el.findall(".//Abstract/AbstractText")) if t)
        entrez = 0
        for d in el.findall(".//PubmedData/History/PubMedPubDate"):
            if d.get("PubStatus") in ("entrez", "pubmed"):
                entrez = date_int(d) if not entrez or d.get("PubStatus") == "entrez" else entrez
        m = re.search(r"\d{4}", el.findtext(".//PubDate/Year") or el.findtext(".//PubDate/MedlineDate") or "")
        rows.append((pmid, title, abstract, entrez, int(m.group()) if m else 0))
        el.clear()
    return rows


def prepare(path):
    global tok
    if tok is None:
        tok = AutoTokenizer.from_pretrained(MODEL)
    rows = parse(path)
    enc = tok([[t, a] if a else t for _, t, a, _, _ in rows], truncation=True, max_length=512)
    # compact arrays instead of lists of lists (lists of Python ints take ~10x the memory)
    lens = np.array([len(x) for x in enc["input_ids"]], dtype=np.int64)
    ids = np.fromiter((t for x in enc["input_ids"] for t in x), dtype=np.int32, count=int(lens.sum()))
    types = np.fromiter((t for x in enc["token_type_ids"] for t in x), dtype=np.int8, count=int(lens.sum()))
    meta = [(r[0], r[3], r[4], bool(r[2])) for r in rows]  # pmid, entrez, pubyear, has_abstract
    return path, meta, lens, ids, types


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--shard", type=int, default=0)
    ap.add_argument("--nshards", type=int, default=1)
    ap.add_argument("--workers", type=int, default=6)
    ap.add_argument("--max_tokens", type=int, default=65536, help="padded tokens per batch")
    args = ap.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    files = sorted(SRC.glob("pubmed*n*.xml.gz"))[args.shard::args.nshards]
    todo = [f for f in files if not (OUT / f.name.replace(".xml.gz", ".npz")).exists()]
    print(f"shard {args.shard}/{args.nshards}: {len(files)} files, {len(todo)} to do", flush=True)

    torch.set_num_threads(4)
    model = AutoModel.from_pretrained(MODEL, dtype=torch.float16).cuda().eval()
    t_start, n_done = time.time(), 0
    with Pool(args.workers) as pool, torch.inference_mode():
        # bounded prefetch: at most `workers` files parsed ahead of the GPU (Pool.imap has no backpressure)
        pending = [pool.apply_async(prepare, (f,)) for f in todo[:args.workers]]
        nxt = args.workers
        while pending:
            path, rows, lens, flat_ids, flat_types = pending.pop(0).get()
            if nxt < len(todo):
                pending.append(pool.apply_async(prepare, (todo[nxt],)))
                nxt += 1
            starts = np.concatenate([[0], np.cumsum(lens)[:-1]])
            emb = np.zeros((len(lens), 768), dtype=np.float16)
            order = np.argsort(lens, kind="stable")
            i = 0
            while i < len(order):
                # sorted by length: the last record of the batch sets the padding; keep within the token budget
                bs = min(1024, len(order) - i)
                while bs > 1 and bs * lens[order[i + bs - 1]] > args.max_tokens:
                    bs //= 2
                idx = order[i:i + bs]
                L = int(lens[idx].max())
                x, tt, mask = (np.zeros((len(idx), L), dtype=np.int64) for _ in range(3))
                for r, j in enumerate(idx):
                    a, n = starts[j], lens[j]
                    x[r, :n], tt[r, :n], mask[r, :n] = flat_ids[a:a + n], flat_types[a:a + n], 1
                out = model(input_ids=torch.from_numpy(x).cuda(), attention_mask=torch.from_numpy(mask).cuda(),
                            token_type_ids=torch.from_numpy(tt).cuda())
                emb[idx] = out.last_hidden_state[:, 0, :].float().cpu().numpy().astype(np.float16)
                i += len(idx)
            assert np.isfinite(emb.astype(np.float32)).all(), path
            name = OUT / path.name.replace(".xml.gz", ".npz")
            tmp = name.with_suffix(".tmp.npz")
            np.savez(tmp, emb=emb, pmid=np.array([r[0] for r in rows], dtype=np.int64),
                     entrez=np.array([r[1] for r in rows], dtype=np.int32),
                     pubyear=np.array([r[2] for r in rows], dtype=np.int16),
                     has_abstract=np.array([r[3] for r in rows]), n_tokens=lens.astype(np.int16))
            os.replace(tmp, name)
            n_done += len(rows)
            el = time.time() - t_start
            print(f"{time.strftime('%T')} {path.name}: {len(rows)} recs, total {n_done} in {el / 60:.1f} min "
                  f"({n_done / el:.0f} rec/s)", flush=True)
    print("done", flush=True)


if __name__ == "__main__":
    main()
