"""LGAR stage 2: monoT5-3B tie-breaking within records that got the same LLM score, then metrics.

monoT5 is pointwise, so scoring every record and sorting by (LLM score, monoT5 score) gives exactly LGAR's
`create_ranking_pointwise` (which scores each tied group separately). As in LGAR's MonoT5Client:
input "Query: {q} Document: {title} {abstract} Relevant:", truncated to 512 tokens, score = logit("▁true") -
logit("▁false") at the first decoder step, fp32. Query = review title only (paper: "In all combinations, monoT5
uses the title as query"; their code would pass title + research questions with the rq system message).

Checkpoint: the paper says "monoT5 in the 3B variant" fine-tuned on MS MARCO without naming the HF repo; we use
castorini/monot5-3b-msmarco-10k (pinned revision below). Batched with padding instead of one record at a time.

Cache: results/lgar/monot5-3b-msmarco-10k__title/<review>.csv, one file per review, written atomically; finished
reviews are skipped on a rerun.

    CUDA_VISIBLE_DEVICES=1 .venv/bin/python scripts/lgar_rerank.py            # monoT5 scores (GPU)
    .venv/bin/python scripts/lgar_rerank.py --evaluate                        # combine with LLM scores, metrics
    add --split test_other for the other 11 CLEF TAR 2019 test reviews (outputs *_test_other.csv)
"""
import argparse, json, os, sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
import screening  # noqa: E402
sys.path.insert(0, str(ROOT / "scripts"))
from lgar_openrouter import load  # noqa: E402  (records + LGAR info per split)

MONOT5 = "castorini/monot5-3b-msmarco-10k"
MONOT5_REV = "bc0c419a438c81f592f878ce32430a1823f5db6c"
T5_DIR = screening.RESULTS / "lgar" / "monot5-3b-msmarco-10k__title"
LLM_RUN = screening.RESULTS / "lgar" / "llama-3.3-70b__coreweave-fp16__scale0-19__rq"
INFO = ROOT / "external" / "lgar" / "implementation" / "data" / "tar2019" / "intervention" / "info.json"


def score_monot5(batch_size, split):
    import torch
    from transformers import T5ForConditionalGeneration, T5Tokenizer

    records, info = load(split)
    # local copy of the pinned revision (runs/lgar-monot5.sh downloads and checks it), else the Hub
    src, rev = (os.environ["MONOT5_PATH"], None) if os.environ.get("MONOT5_PATH") else (MONOT5, MONOT5_REV)
    tok = T5Tokenizer.from_pretrained(src, revision=rev, legacy=False)
    model = T5ForConditionalGeneration.from_pretrained(src, revision=rev, torch_dtype=torch.float32)
    model = model.cuda().eval()
    true_id, false_id = tok.convert_tokens_to_ids("▁true"), tok.convert_tokens_to_ids("▁false")
    T5_DIR.mkdir(parents=True, exist_ok=True)

    for review, df in records.groupby("review"):
        out = T5_DIR / f"{review}.csv"
        if out.exists():
            continue
        query = info[review]["title"]
        texts = [f"Query: {query} Document: {t} {a} Relevant:" for t, a in zip(df.title, df.abstract)]
        scores = []
        for i in range(0, len(texts), batch_size):
            enc = tok(texts[i:i + batch_size], return_tensors="pt", padding=True, truncation=True,
                      max_length=512).to("cuda")
            start = torch.full((enc.input_ids.shape[0], 1), model.config.decoder_start_token_id, device="cuda")
            with torch.no_grad():
                logits = model(**enc, decoder_input_ids=start).logits[:, 0, :]
            scores += (logits[:, true_id] - logits[:, false_id]).tolist()
        tmp = out.with_suffix(".tmp")
        pd.DataFrame({"review": review, "pmid": df.pmid.values, "monot5": scores}).to_csv(tmp, index=False)
        os.replace(tmp, out)
        print(review, len(df), flush=True)


def evaluate(split):
    records, info = load(split)
    records = screening.add_bm25(records, info)
    sfx = "" if split == "test" else f"_{split}"
    llm = pd.read_csv(LLM_RUN / f"scores{sfx}.csv", dtype={"pmid": str})
    t5 = pd.concat(pd.read_csv(T5_DIR / f"{r}.csv", dtype={"pmid": str}) for r in sorted(records.review.unique()))
    df = records.merge(llm[["review", "pmid", "llm_score", "status"]], on=["review", "pmid"], how="left") \
                .merge(t5, on=["review", "pmid"], how="left")
    assert df.llm_score.notna().all() and df.monot5.notna().all(), "missing LLM or monoT5 scores"
    print("LLM status:", df.status.value_counts().to_dict())
    # LGAR ranking: LLM score, ties by monoT5 -> one rank score per review
    df = df.sort_values(["review", "llm_score", "monot5"], ascending=[True, False, False])
    df["lgar"] = -df.groupby("review").cumcount().astype(float)
    tables = {"LGAR (LLM + monoT5)": "lgar", "LLM only, BM25 ties": "llm_score", "monoT5-3B alone (title)": "monot5"}
    rows = []
    for name, col in tables.items():
        t = screening.evaluate(df, col)
        t.insert(0, "system", name)
        rows.append(t)
    res = pd.concat(rows)
    print(res[["system", "MAP", "TNR@95%", "R@10%", "R@20%", "WSS@95%", "WSS@100%", "reviews"]].to_string())
    # per-review scores for paired tests
    per = []
    for name, col in tables.items():
        for review, g in df.groupby("review"):
            ranked = g.sort_values([col, "bm25", "pmid"], ascending=[False, False, True])
            for label in ("label_abs", "label_content"):
                m = screening.metrics(ranked[label])
                if m:
                    per.append({"system": name, "review": review, "level": label.removeprefix("label_"), **m})
    pd.DataFrame(per).to_csv(LLM_RUN / f"per_review{sfx}.csv", index=False)
    df[["review", "pmid", "llm_score", "monot5", "lgar"]].to_csv(LLM_RUN / f"final_ranking{sfx}.csv", index=False)
    print("wrote", LLM_RUN / f"per_review{sfx}.csv")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--evaluate", action="store_true")
    ap.add_argument("--batch-size", type=int, default=32)
    ap.add_argument("--split", default="test", choices=["test", "test_other"])
    args = ap.parse_args()
    evaluate(args.split) if args.evaluate else score_monot5(args.batch_size, args.split)
