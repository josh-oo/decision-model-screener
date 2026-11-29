"""Checkpoint selection on val for the 4B and 9B final runs (user, 2026-11-27).

  score  RUN SIZE STEP   score runs/final/RUN/adapter-stepSTEP on the val reviews, exactly as the in-training evals do
                         (adapter not merged, fp32 readout) -> RUN/val_scores_ckpt/step-STEP.jsonl
  stage2 RUN SIZE        pick the stage-1 checkpoint with the best val MAP abs (saved adapters + the last step; ties ->
                         later step); if it is not the last step, train stage 2 from it (merged; lr 1e-4, warmup 10%,
                         seed 1, as 2_train.ipynb) -> runs/final/<SIZE>_cochrane_lr0.0001_step<N>_dta_seed1
  final  SIZE            the final model = the better of stage 2 from the last step and stage 2 from the best stage-1
                         checkpoint, by val MAP abs (ties -> the last step) -> runs/final/selection_<SIZE>.json

Rule fixed before any of these checkpoints was scored. Val only; test is scored once, afterwards, on the selected model.
Needs SCREENER_DATA, SCREENER_RUNS, ONEJEV and CUDA_VISIBLE_DEVICES set (runs/ckpt-select.sh).
"""
import json, sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "release"))
from screener import RUNS, DATA, model  # noqa: E402
from screener.data import read  # noqa: E402
from screener.metrics import summary  # noqa: E402

KEY = "MAP"


def map_abs(f: Path) -> float:
    return float(summary(pd.read_json(f, lines=True)).loc["abstract", KEY])


def stage1_table(run: str) -> dict:
    """{step: val MAP abs} over the saved adapters and the last step."""
    d = RUNS / run
    last = json.loads((d / "log.jsonl").read_text().splitlines()[-1])["steps"]
    table = {int(f.stem.split("-")[1]): map_abs(f) for f in (d / "val_scores_ckpt").glob("step-*.jsonl")}
    table[last] = map_abs(d / "val_scores" / f"step-{last:06d}.jsonl")
    return dict(sorted(table.items())), last


cmd = sys.argv[1]
if cmd == "score":
    run, size, step = sys.argv[2], sys.argv[3], int(sys.argv[4])
    out = RUNS / run / "val_scores_ckpt" / f"step-{step:06d}.jsonl"
    if out.exists():
        sys.exit(0)
    rows = read(DATA / "rows" / "benchmark" / "val.jsonl")
    meta = pd.DataFrame(read(DATA / "rows" / "benchmark" / "val.meta.jsonl"))
    bundle = model.load(model.base_model(size), RUNS / run / f"adapter-step{step}", "cuda:0", merge=False)
    meta.insert(2, "p", model.score(bundle, rows, "cuda:0"))
    out.parent.mkdir(exist_ok=True)
    tmp = out.with_suffix(".tmp")
    meta.drop(columns="label_source").to_json(tmp, orient="records", lines=True)
    tmp.rename(out)
    print(f"{run} step {step}: MAP abs {map_abs(out)}")

elif cmd == "stage2":
    run, size = sys.argv[2], sys.argv[3]
    table, last = stage1_table(run)
    best = max(table, key=lambda s: (table[s], s))
    print(f"{run} stage-1 val MAP abs: {table}; best step {best} (last {last})")
    (RUNS / run / "ckpt_table.json").write_text(json.dumps({"MAP abs": table, "best": best, "last": last}, indent=1))
    if best != last:
        start = model.merge(run, model.base_model(size), adapter=f"adapter-step{best}")
        model.train(f"{size}_cochrane_lr0.0001_step{best}_dta_seed1", str(start), "dta", lr=1e-4, warmup_frac=0.1,
                    seed=1, gradient_checkpointing=True)

elif cmd == "stage2from":  # stage 2 from one saved stage-1 checkpoint (0.8B checkpoint study, runs/ckpt-study-0.8B.sh)
    run, size, step, seed = sys.argv[2], sys.argv[3], int(sys.argv[4]), int(sys.argv[5])
    start = model.merge(run, model.base_model(size), adapter=f"adapter-step{step}")
    model.train(f"{size}_cochrane_lr0.0001_step{step}_dta_seed{seed}", str(start), "dta", lr=1e-4, warmup_frac=0.1,
                seed=seed, gradient_checkpointing=size != "0.8B")

elif cmd == "final":
    size = sys.argv[2]
    run = f"{size}_cochrane_lr0.0001_seed1"
    ck = json.loads((RUNS / run / "ckpt_table.json").read_text())
    cands = {ck["last"]: f"{size}_cochrane_lr0.0001_dta_seed1"}
    if ck["best"] != ck["last"]:
        cands[ck["best"]] = f"{size}_cochrane_lr0.0001_step{ck['best']}_dta_seed1"
    res = {}
    for step, name in cands.items():
        f = sorted((RUNS / name / "val_scores").glob("step-*.jsonl"))[-1]
        res[step] = {"run": name, "val MAP abs": map_abs(f)}
    pick = max(res, key=lambda s: (res[s]["val MAP abs"], s == ck["last"]))
    sel = {"size": size, "stage1_step": pick, "final_run": res[pick]["run"], "candidates": res,
           "stage1_MAP_abs": ck["MAP abs"], "rule": __doc__.split("\n\n")[1]}
    (RUNS / f"selection_{size}.json").write_text(json.dumps(sel, indent=1))
    print(json.dumps(sel, indent=1))
