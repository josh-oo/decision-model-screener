"""Screen the top-N dense candidates of one review with a 0.8B decision model in PyTorch (no vLLM).

  CUDA_VISIBLE_DEVICES=0 .venv/bin/python scripts/expansion_dense_screen.py --review CD005139 --n 40000

Model: Cochrane -> DTA stage 2, seed 1 (the training recipe of paper/NOTES.md 2026-11-24), last checkpoint:
runs/OneJev-0.8B__cochrane-only_neg1__slot-causal__lora16__seed1/merged/adapter (stage 1 merged by
scripts/export_onejev_merged.py) + LoRA runs/OneJev-0.8B-cochraneonly-slot__clefdta2018train__lr1e-4-ep1__seed1/adapter.
Scoring is OneJev's own (train.common.collect_slot_logits, as scripts/score_onejev.py): P(include) = softmax over the
two option letters, taken for "yes". Rows are built like the val rows: the review's state copied from the val data,
question = slot_format.question({"title", "abstract"}) with texts from the local baseline XML
(scripts/expansion_dense_texts.py). Records without abstract are scored on the title. None is dropped (asserted).

Checks: (1) for records in the review's Boolean set, the rebuilt question equals the val row's; (2) their scores
against the model's saved val scores. Threshold: leave-one-review-out, 95% abstract-level sensitivity pooled over the
other val reviews' saved scores of the same model (as scripts/expansion_val.py loo_thresholds).
Output: runs/expansion_dense/screen/<review>__top<n>.jsonl (scores), results/expansion_dense/screen_<review>.json.
"""
import argparse, json, sys, time
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "src"), str(ROOT / "scripts"), str(ROOT / "external" / "OneJev")]
import expansion_val as ev  # noqa: E402
import slot_format as sf  # noqa: E402

STAGE1 = ROOT / "runs" / "OneJev-0.8B__cochrane-only_neg1__slot-causal__lora16__seed1" / "merged" / "adapter"
RUN2 = ROOT / "runs" / "OneJev-0.8B-cochraneonly-slot__clefdta2018train__lr1e-4-ep1__seed1"
VALDATA = ROOT / "data/processed/onejev/review-criteria__record-title+abstract__label-abstract_else_final__train-neg1__plus-cochrane-train_neg1__slot"


def loo_threshold(scores, rid, target=0.95):
    pos = sorted((r["p"] for r in scores if r["review_id"] != rid and r["label_abstract"]), reverse=True)
    return pos[max(0, int(-(-target * len(pos) // 1)) - 1)]


def to_read(order, gold, frac):
    """Records read in this order until `frac` of the gold records in the list are found."""
    hits = np.cumsum([p in gold for p in order])
    need = int(np.ceil(frac * hits[-1]))
    return int(np.searchsorted(hits, need) + 1) if need else 0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--review", default="CD005139")
    ap.add_argument("--query", default="hyde-opus")
    ap.add_argument("--n", type=int, default=40000)
    ap.add_argument("--batch-tokens", type=int, default=32768)
    args = ap.parse_args()
    rid = args.review
    import torch
    from peft import PeftModel
    from train import common

    cands = [json.loads(l) for l in open(ROOT / "data/processed/expansion_dense" / f"{rid}__{args.query}__top{args.n}.jsonl")]
    val_rows = {}
    for meta, row in zip(open(VALDATA / "val.meta.jsonl"), open(VALDATA / "val.jsonl")):
        m = json.loads(meta)
        if m["review_id"] == rid:
            val_rows[m["record_id"].removeprefix("pmid:")] = json.loads(row)
    state = next(iter(val_rows.values()))["state"]
    rows, same, differ = [], 0, []
    for c in cands:
        rec = {"title": c["title"]}
        if c["abstract"]:
            rec["abstract"] = c["abstract"]
        q = sf.question(rec)
        rows.append({"id": f"{rid}|pmid:{c['pmid']}", "source": "abstract", "task": "screening", "state": state,
                     "question": {"type": "noul", "instructions": q}, "target": {"yes": 0.0, "no": 1.0}})
        if c["pmid"] in val_rows:
            if val_rows[c["pmid"]]["question"]["instructions"] == q:
                same += 1
            else:
                differ.append(c["pmid"])
    print(f"{len(rows)} rows; {same + len(differ)} in the Boolean set: {same} identical text, {len(differ)} differ",
          flush=True)

    bundle = common.load_bundle(str(STAGE1), device="cuda:0", dtype="bfloat16")
    bundle.model = PeftModel.from_pretrained(bundle.model, str(RUN2 / "adapter")).merge_and_unload()
    bundle.model.eval()
    torch.cuda.synchronize()
    t0 = time.time()
    with torch.autocast("cuda", dtype=torch.bfloat16):
        scored = common.collect_slot_logits(bundle, rows, max_len=10 ** 6, batch_tokens=args.batch_tokens, max_rows=64,
                                            device="cuda:0", quiet=False)
    torch.cuda.synchronize()
    secs = time.time() - t0
    assert len(scored) == len(rows) and sorted(s.idx for s in scored) == list(range(len(rows))), "records were skipped"
    p = np.zeros(len(rows))
    for s in scored:
        assert s.labels == ["yes", "no"]
        p[s.idx] = torch.softmax(torch.tensor(s.logits, dtype=torch.float32), -1)[0].item()

    out = ROOT / "runs" / "expansion_dense" / "screen" / f"{rid}__top{args.n}.jsonl"
    out.parent.mkdir(parents=True, exist_ok=True)
    with open(out, "w") as f:
        for c, pr in zip(cands, p):
            f.write(json.dumps({"pmid": c["pmid"], "dense_rank": c["dense_rank"], "p": pr,
                                "abstract": bool(c["abstract"])}) + "\n")

    # checks and metrics
    rv = ev.reviews()[rid]
    saved = [json.loads(l) for l in open(sorted((RUN2 / "val_scores").glob("step-*.jsonl"))[-1])]
    mine = {c["pmid"]: pr for c, pr in zip(cands, p)}
    pairs = [(mine[r["record_id"].removeprefix("pmid:")], r["p"]) for r in saved
             if r["review_id"] == rid and r["record_id"].removeprefix("pmid:") in mine]
    a, b = np.array(pairs).T
    import pandas as pd
    spearman = pd.Series(a).rank().corr(pd.Series(b).rank())
    thr = loo_threshold(saved, rid)
    kept = p >= thr
    pm = [c["pmid"] for c in cands]
    inb = np.array([x in rv["boolean"] for x in pm])
    res = {"review": rid, "n": len(rows), "with_abstract": int(sum(bool(c["abstract"]) for c in cands)),
           "seconds": round(secs, 1), "rec_per_s": round(len(rows) / secs, 1),
           "boolean_overlap": len(pairs), "text_identical": same, "text_differs": differ[:20],
           "spearman_vs_saved": round(float(spearman), 5), "max_abs_diff_vs_saved": round(float(np.abs(a - b).max()), 4),
           "threshold_loo95": thr, "kept": int(kept.sum()), "kept_in_boolean": int((kept & inb).sum()),
           "kept_outside_boolean": int((kept & ~inb).sum())}
    order_model = [pm[i] for i in np.argsort(-p, kind="stable")]
    for level in ("abs", "content"):
        gold = rv[level] & set(pm)
        res[f"{level}_includes_total"] = len(rv[level])
        res[f"{level}_in_top{args.n}"] = len(gold)
        res[f"{level}_kept"] = sum(1 for i, x in enumerate(pm) if x in gold and kept[i])
        for frac in (0.95, 1.0):
            res[f"{level}_read_{int(frac * 100)}_dense_order"] = to_read(pm, gold, frac)
            res[f"{level}_read_{int(frac * 100)}_model_order"] = to_read(order_model, gold, frac)
    OUTR = ROOT / "results" / "expansion_dense"
    OUTR.mkdir(parents=True, exist_ok=True)
    (OUTR / f"screen_{rid}.json").write_text(json.dumps(res, indent=1))
    print(json.dumps(res, indent=1))


if __name__ == "__main__":
    main()
