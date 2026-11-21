"""Score the val requests with a OneJev slot-readout model (base weights, optionally plus a LoRA adapter).

  python scripts/score_onejev.py --run <run dir name> --data <onejev data dir name> --model <path> \
      [--adapter <dir>] --step N --gpu 0

Rendering, readout and batching are OneJev's own (train.common.collect_slot_logits: frozen production prompt, no
option permutation, indent-2 state), so the scores are those the model gives when served. P(include) = softmax over
the two option letters, taken for "yes". Every val record is scored (asserted); none is dropped for length.

Appends to runs/<run>/val_metrics.jsonl and writes runs/<run>/val_scores/step-NNNNNN.jsonl with the same columns and
metric code as scripts/train_decision_model.py (ranking per review by P(include), ties broken by record id;
MAP / WSS@95% / TNR@95% / R@10% at CLEF TAR abstract level and content level ("final")).

score_val() and load_val() are also used by scripts/train_onejev.py to score inside the training process.
"""
import argparse, json, os, sys, time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data" / "processed"


def load_val(data: str):
    """val rows, their meta and {(review_id, record_id): (label_abstract, label_final)}."""
    src = DATA / "onejev" / data
    rows = [json.loads(l) for l in open(src / "val.jsonl")]
    meta = [json.loads(l) for l in open(src / "val.meta.jsonl")]
    assert len(rows) == len(meta)
    needed = {(m["review_id"], m["record_id"]) for m in meta}
    labels = {}
    for line in open(DATA / "training" / "records.jsonl"):
        r = json.loads(line)
        if (r["review_id"], r["record_id"]) in needed:
            labels[r["review_id"], r["record_id"]] = (r["label_abstract"], r["label_final"])
    assert len(labels) == len(needed), "val records missing from records.jsonl"
    return rows, meta, labels


def score_val(bundle, rows, meta, labels, run: str, data: str, step: int, batch_tokens: int, device: str,
              extra_info: dict) -> dict:
    """Score every val row with bundle.model as it is now, write val_scores/step-NNNNNN.jsonl and append to
    val_metrics.jsonl and score_info.jsonl. Returns the metrics."""
    import numpy as np
    import pandas as pd
    import torch
    from train import common  # OneJev
    from screening import metrics

    RUN = ROOT / "runs" / run
    RUN.mkdir(parents=True, exist_ok=True)
    out_scores = RUN / "val_scores" / f"step-{step:06d}.jsonl"
    assert not out_scores.exists(), f"{out_scores} exists"

    t0 = time.time()
    with torch.autocast("cuda", dtype=torch.bfloat16):
        scored = common.collect_slot_logits(bundle, rows, max_len=10**6, batch_tokens=batch_tokens, max_rows=64,
                                            device=device, quiet=True)
    secs = time.time() - t0
    assert len(scored) == len(rows) and sorted(s.idx for s in scored) == list(range(len(rows))), "records were skipped"
    p = np.zeros(len(rows))
    for s in scored:
        assert s.labels == ["yes", "no"]
        p[s.idx] = torch.softmax(torch.tensor(s.logits, dtype=torch.float32), -1)[0].item()

    df = pd.DataFrame({"review_id": [m["review_id"] for m in meta], "record_id": [m["record_id"] for m in meta],
                       "p": p,
                       "label_abstract": [labels[m["review_id"], m["record_id"]][0] for m in meta],
                       "label_final": [labels[m["review_id"], m["record_id"]][1] for m in meta]})
    out = {}
    for level in ("abstract", "final"):
        per_review = []
        for _, g in df.groupby("review_id"):
            m = metrics(g.sort_values(["p", "record_id"], ascending=[False, True])[f"label_{level}"].astype(int))
            if m:
                per_review.append(m)
        mean = pd.DataFrame(per_review).mean() * 100
        for name, key in (("MAP", "map"), ("WSS@95%", "wss95"), ("TNR@95%", "tnr95"), ("R@10%", "r10")):
            out[f"{key}_{level}"] = round(float(mean[name]), 2)
        out[f"reviews_{level}"] = len(per_review)

    out_scores.parent.mkdir(exist_ok=True)
    df.to_json(out_scores, orient="records", lines=True)
    # val_metrics.jsonl exactly as scripts/train_decision_model.py writes it: step, epoch, metrics. Epoch = train rows
    # seen up to this step (OneJev's log.jsonl) / train rows.
    epoch = 0.0
    if step and (RUN / "log.jsonl").exists():
        logged = [r for r in map(json.loads, open(RUN / "log.jsonl")) if "examples" in r and r["step"] <= step]
        n_train = sum(1 for _ in open(DATA / "onejev" / data / "train.jsonl"))
        seen = (logged[-1]["examples"] + (step - logged[-1]["step"]) * logged[-1]["rows_per_step"]) if logged \
            else step * 64
        epoch = round(seen / n_train, 2)
    rec = {"step": step, "epoch": epoch, **out}
    with open(RUN / "val_metrics.jsonl", "a") as f:
        f.write(json.dumps(rec) + "\n")
    with open(RUN / "score_info.jsonl", "a") as f:
        f.write(json.dumps({"step": step, **extra_info, "records": len(rows), "score_seconds": round(secs, 1)}) + "\n")
    print(f"step {step} (epoch {epoch}):", out, flush=True)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", required=True, help="directory name under runs/")
    ap.add_argument("--data", required=True, help="directory name under data/processed/onejev/")
    ap.add_argument("--model", required=True, help="base model directory")
    ap.add_argument("--adapter", help="LoRA adapter directory (merged into the base before scoring)")
    ap.add_argument("--step", type=int, required=True)
    ap.add_argument("--gpu", default="1", help="physical GPU index")
    ap.add_argument("--batch-tokens", type=int, default=32768)
    args = ap.parse_args()

    os.environ["CUDA_DEVICE_ORDER"] = "PCI_BUS_ID"
    os.environ["CUDA_VISIBLE_DEVICES"] = args.gpu
    from train import common  # OneJev

    assert not (ROOT / "runs" / args.run / "val_scores" / f"step-{args.step:06d}.jsonl").exists()
    rows, meta, labels = load_val(args.data)
    bundle = common.load_bundle(args.model, device="cuda:0", dtype="bfloat16")
    if args.adapter:
        from peft import PeftModel
        bundle.model = PeftModel.from_pretrained(bundle.model, args.adapter).merge_and_unload()
    bundle.model.eval()
    score_val(bundle, rows, meta, labels, args.run, args.data, args.step, args.batch_tokens, "cuda:0",
              {"model": args.model, "adapter": args.adapter})


sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "external" / "OneJev"))
if __name__ == "__main__":
    main()
