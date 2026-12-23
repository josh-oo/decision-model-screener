"""Rescore saved slot-model runs on the val reviews with the fp32 readout (FINDINGS entry 30).

For each run: load its start model + final adapter (unmerged, as at training time), score the 27,870 val records and
write runs/<run>/val_scores_fp32/step-<last step>.jsonl next to the original bf16 val_scores/ (never overwritten).
--check-bf16 first rescores with the old bf16 readout and reports whether it reproduces the saved file (same inputs).

    .venv/bin/python scripts/rescore_fp32.py --gpu 0 --runs RUN [RUN ...] [--check-bf16]
"""
import argparse
import json
import os
import sys
from pathlib import Path

ap = argparse.ArgumentParser()
ap.add_argument("--runs", nargs="+", required=True)
ap.add_argument("--gpu", default="0")
ap.add_argument("--check-bf16", action="store_true")
a = ap.parse_args()
os.environ["CUDA_DEVICE_ORDER"] = "PCI_BUS_ID"
os.environ["CUDA_VISIBLE_DEVICES"] = a.gpu
ROOT = Path(__file__).resolve().parent.parent
os.environ.setdefault("SCREENER_RUNS", str(ROOT / "runs"))
os.environ.setdefault("SCREENER_DATA", str(ROOT / "data" / "release"))
os.environ.setdefault("ONEJEV", str(ROOT / "external" / "OneJev"))
sys.path.insert(0, str(ROOT / "release"))

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
import torch  # noqa: E402
from screener import DATA, RUNS, model  # noqa: E402
from screener.data import read  # noqa: E402

rows = read(DATA / "rows" / "benchmark" / "val.jsonl")
meta = pd.DataFrame(read(DATA / "rows" / "benchmark" / "val.meta.jsonl")).drop(columns="label_source")


def load_run(run):
    """A trained run: its start model (from OneJev's args.json) plus its final adapter, unmerged as at training time."""
    start = Path(json.loads((RUNS / run / "args.json").read_text())["model"])
    return model.load(start if start.is_absolute() else RUNS.parent / start, RUNS / run / "adapter", merge=False)


for run in a.runs:
    saved = sorted((RUNS / run / "val_scores").glob("step-*.jsonl"))[-1]
    out = RUNS / run / "val_scores_fp32" / saved.name
    if out.exists():
        print(f"{run}: done already", flush=True)
        continue
    old = pd.read_json(saved, lines=True)
    # the run's own records in its own order (cross-fit runs score only their fold's reviews)
    key = list(zip(meta.review_id, meta.record_id))
    pos = {k: i for i, k in enumerate(key)}
    idx = [pos[k] for k in zip(old.review_id, old.record_id)]
    sub_rows, sub_meta = [rows[i] for i in idx], meta.iloc[idx].reset_index(drop=True)
    try:
        bundle = load_run(run)
    except OSError as e:  # start model gone (e.g. a merged stage-1 model that was deleted): report, go on
        print(f"{run}: SKIPPED, start model not loadable: {str(e)[:200]}", flush=True)
        continue
    print(f"{run}: output layer {type(bundle.model.get_output_embeddings()).__name__}, {len(idx):,} records", flush=True)
    if a.check_bf16:
        p16 = model.score(bundle, sub_rows, fp32=False)
        chk = sub_meta.copy()
        chk.insert(2, "p", p16)
        (RUNS / run / "val_scores_bf16_rescore").mkdir(exist_ok=True)
        chk.to_json(RUNS / run / "val_scores_bf16_rescore" / saved.name, orient="records", lines=True)
        print(f"{run}: bf16 rescore vs saved: max |dp| {np.abs(p16 - old.p.values).max():.2e}, "
              f"identical {np.mean(p16 == old.p.values):.4f}", flush=True)
    p = model.score(bundle, sub_rows, fp32=True)
    df = sub_meta.copy()
    df.insert(2, "p", p)
    out.parent.mkdir(exist_ok=True)
    df.to_json(out, orient="records", lines=True)
    print(f"{run}: {df.p.nunique():,} distinct scores (bf16: {old.p.nunique():,}) -> {out}", flush=True)
    del bundle
    torch.cuda.empty_cache()
