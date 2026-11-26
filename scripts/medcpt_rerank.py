"""Zero-shot MedCPT baselines (Jin et al. 2023, https://arxiv.org/abs/2307.00589) on the CLEF TAR 2019 Intervention
val (18 reviews) and test (20 reviews) records.

- Cross-encoder (`ncbi/MedCPT-Cross-Encoder`): score = logit of [query, article], max 512 tokens (model card usage).
- Bi-encoder (`ncbi/MedCPT-Query-Encoder` + `ncbi/MedCPT-Article-Encoder`): score = dot product of the [CLS]
  embeddings; query max 64 tokens, article = [title, abstract] pair, max 512 tokens (model card usage).
- Query: the review title (as LGAR's monoT5 and our BM25). Article text for the cross-encoder: "title abstract".
- Records: test = `screening.load_records()` (the same 41,996 pairs as every other system); val =
  data/processed/training/records.jsonl (labels: label_abstract = CLEF abstract-level, label_final = content-level).
  Missing abstract: scored on the title. Never dropped.
- Models: local copies of pinned revisions in data/models/ (runs/download-medcpt.sh; revision in each REVISION file).

Output: results/medcpt/{test,val}_scores.csv (raw scores), per_review.csv, summary.csv.
Ties (none expected for float scores) are broken by BM25 (review title), then PMID, as everywhere else.

    CUDA_VISIBLE_DEVICES=0 .venv/bin/python scripts/medcpt_rerank.py
"""
import json, sys
from pathlib import Path

import pandas as pd
import torch
from transformers import AutoModel, AutoModelForSequenceClassification, AutoTokenizer

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
import screening as S  # noqa: E402

MODELS = ROOT / "data" / "models"
OUT = S.RESULTS / "medcpt"
TRAIN = ROOT / "data" / "processed" / "training"


def load_split(split):
    """(records with review, pmid, title, abstract, label_abs, label_content, bm25), {review: title}"""
    reviews = pd.read_json(TRAIN / "reviews.jsonl", lines=True)
    titles = dict(zip(reviews.review_id, reviews.title))
    if split == "test":
        records, criteria = S.load_records()
        records = S.add_bm25(records, criteria)
        return records, {r: criteria[r]["title"] for r in criteria}   # same titles as BM25 and LGAR's monoT5
    # val = the 17 CLEF TAR 2019 Intervention training reviews of the protocol (FINDINGS entry 11 setup): without
    # CD008201, which has no criteria (and without CD011571/CD012164, already split "test")
    val = reviews[(reviews.split == "val") & reviews.criteria.notna()].review_id.tolist()
    assert len(val) == 17 and "CD008201" not in val
    r = pd.read_json(TRAIN / "records.jsonl", lines=True, dtype={"pmid": str})
    r = r[r.review_id.isin(val)].rename(columns={"review_id": "review", "label_abstract": "label_abs",
                                                  "label_final": "label_content"})
    r["title"], r["abstract"] = r.title.fillna(""), r.abstract.fillna("")
    r["pmid"] = r.pmid.fillna(r.record_id)
    r = r.reset_index(drop=True)
    r["bm25"] = 0.0
    from rank_bm25 import BM25Okapi
    for review, df in r.groupby("review"):
        bm = BM25Okapi([S.tokens(t + " " + a) or ["_"] for t, a in zip(df.title, df.abstract)])
        r.loc[df.index, "bm25"] = bm.get_scores(S.tokens(titles[review]))
    return r, {k: titles[k] for k in val}


@torch.no_grad()
def cross_scores(records, titles, bs=64):
    path = MODELS / "MedCPT-Cross-Encoder"
    tok = AutoTokenizer.from_pretrained(path)
    model = AutoModelForSequenceClassification.from_pretrained(path).cuda().eval()
    out = []
    pairs = [[titles[r], f"{t} {a}".strip()] for r, t, a in zip(records.review, records.title, records.abstract)]
    for i in range(0, len(pairs), bs):
        enc = tok(pairs[i:i + bs], truncation=True, padding=True, return_tensors="pt", max_length=512).to("cuda")
        out += model(**enc).logits.squeeze(dim=1).float().tolist()
    return out


@torch.no_grad()
def bi_scores(records, titles, bs=64):
    qtok = AutoTokenizer.from_pretrained(MODELS / "MedCPT-Query-Encoder")
    qenc = AutoModel.from_pretrained(MODELS / "MedCPT-Query-Encoder").cuda().eval()
    atok = AutoTokenizer.from_pretrained(MODELS / "MedCPT-Article-Encoder")
    aenc = AutoModel.from_pretrained(MODELS / "MedCPT-Article-Encoder").cuda().eval()
    q = {}
    for review, title in titles.items():
        e = qtok([title], truncation=True, padding=True, return_tensors="pt", max_length=64).to("cuda")
        q[review] = qenc(**e).last_hidden_state[0, 0, :]
    out = []
    rows = list(zip(records.review, records.title, records.abstract))
    for i in range(0, len(rows), bs):
        batch = rows[i:i + bs]
        e = atok([[t, a] for _, t, a in batch], truncation=True, padding=True, return_tensors="pt",
                 max_length=512).to("cuda")
        emb = aenc(**e).last_hidden_state[:, 0, :]
        qs = torch.stack([q[r] for r, _, _ in batch])
        out += (emb * qs).sum(-1).float().tolist()
    return out


@torch.no_grad()
def article_criteria_scores(records, bs=64):
    """Article encoder on both sides: review = ["", selection criteria] (no title; the criteria text our decision models
    get, `build_requests.criteria_text`), record = [title, abstract]; score = dot product."""
    sys.path.insert(0, str(ROOT / "scripts"))
    from build_requests import criteria_text
    reviews = pd.read_json(TRAIN / "reviews.jsonl", lines=True)
    crit = {r: criteria_text(c) for r, c, s in zip(reviews.review_id, reviews.criteria, reviews.source)
            if s == "tar2019" and isinstance(c, dict)}
    atok = AutoTokenizer.from_pretrained(MODELS / "MedCPT-Article-Encoder")
    aenc = AutoModel.from_pretrained(MODELS / "MedCPT-Article-Encoder").cuda().eval()
    q, cut = {}, 0
    for review in records.review.unique():
        pair = [["", crit[review]]]
        cut += len(atok(pair)["input_ids"][0]) > 512
        e = atok(pair, truncation=True, padding=True, return_tensors="pt", max_length=512).to("cuda")
        q[review] = aenc(**e).last_hidden_state[0, 0, :]
    print(f"criteria truncated at 512 tokens: {cut} of {len(q)} reviews")
    out = []
    rows = list(zip(records.review, records.title, records.abstract))
    for i in range(0, len(rows), bs):
        batch = rows[i:i + bs]
        e = atok([[t, a] for _, t, a in batch], truncation=True, padding=True, return_tensors="pt",
                 max_length=512).to("cuda")
        emb = aenc(**e).last_hidden_state[:, 0, :]
        out += (emb * torch.stack([q[r] for r, _, _ in batch])).sum(-1).float().tolist()
    return out


SCORERS = {"cross": lambda r, t: cross_scores(r, t), "bi": lambda r, t: bi_scores(r, t),
           "art_crit": lambda r, t: article_criteria_scores(r)}
SYSTEMS = (("MedCPT cross-encoder (title)", "cross"), ("MedCPT bi-encoder (title)", "bi"),
           ("MedCPT article encoder, both sides (criteria only)", "art_crit"), ("BM25 (title)", "bm25"))


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    revisions = {m: (MODELS / m / "REVISION").read_text().strip() for m in
                 ("MedCPT-Cross-Encoder", "MedCPT-Query-Encoder", "MedCPT-Article-Encoder")}
    (OUT / "revisions.json").write_text(json.dumps(revisions, indent=1))
    per, summ = [], []
    for split in ("val", "test"):
        records, titles = load_split(split)
        path = OUT / f"{split}_scores.csv"
        cached = pd.read_csv(path, dtype={"pmid": str}) if path.exists() else records[["review", "pmid"]].copy()
        n = len(records)
        records = records.merge(cached.drop(columns=["label_abs", "label_content"], errors="ignore"),
                                on=["review", "pmid"], how="left")
        assert len(records) == n
        for col, fn in SCORERS.items():   # compute only score columns that are missing
            if col not in records or records[col].isna().any():
                records[col] = fn(records, titles)
        # keep rows of reviews no longer in the split (e.g. CD008201 in old val files) out of the new file
        records[["review", "pmid", *SCORERS, "label_abs", "label_content"]].to_csv(path, index=False)
        print(f"{split}: {records.review.nunique()} reviews, {len(records)} records, "
              f"{int((records.abstract == '').sum())} title only")
        for name, col in SYSTEMS:
            t = S.evaluate(records, col)
            t.insert(0, "system", name)
            t.insert(0, "split", split)
            summ.append(t)
            for review, g in records.groupby("review"):
                ranked = g.sort_values([col, "bm25", "pmid"], ascending=[False, False, True])
                for label in ("label_abs", "label_content"):
                    m = S.metrics(ranked[label])
                    if m:
                        per.append({"split": split, "system": name, "review": review,
                                    "level": label.removeprefix("label_"), **m})
    pd.DataFrame(per).to_csv(OUT / "per_review.csv", index=False)
    summ = pd.concat(summ)
    summ.to_csv(OUT / "summary.csv")
    cols = ["split", "system", "MAP", "TNR@95%", "R@10%", "R@20%", "WSS@95%", "WSS@100%", "reviews"]
    print(summ[cols].to_string())


if __name__ == "__main__":
    main()
