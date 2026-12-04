"""Score the TREC CT judged pairs (scripts/trec_ct_rows.py) with a decision model or a Qwen3-Reranker, vLLM, fp32 readout.

  ~/.venvs/vllm/bin/python scripts/score_trec_ct.py decision RUN_DIR NAME [--years 2021 2022] [--limit N] [--tag T]
  ~/.venvs/vllm/bin/python scripts/score_trec_ct.py reranker MODEL_DIR NAME --task {relevant,eligible} [...]

- decision: RUN_DIR = runs/final/<run> (merged adapter as scripts/score_vllm.py). One 3-option Choice question per
  pair; p = softmax over the 3 option letters (eligible, excluded, not relevant). Same engine settings and readout as
  scripts/score_vllm.py.
- reranker: MODEL_DIR = data/models/Qwen3-Reranker-* (zero-shot) or runs/reranker_ft/<run>/stage2cont/merged
  (fine-tuned with our recipe). Model-card format as scripts/score_baseline_vllm.py, Query = the trial text (the
  criteria side, as in screening), Document = the patient; two fixed instructions (TASKS), one per run. p = p(yes).
Prompts longer than MAX_TOKENS are shortened by cutting the end of the trial's eligibility criteria (the patient and
the question stay); the count is logged. Never drops a pair.
Writes runs/trec_ct/<NAME><tag>/<year>_scores.jsonl (topic, trial, label, p_* ) and speed.jsonl; a year with scores
is skipped (2022 = test: scored once per frozen model).
"""
import argparse, json, sys, time
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
MAX_TOKENS = 8192
TASKS = {"relevant": "Given the eligibility information of a clinical trial, judge whether the patient description "
                     "is relevant to the trial",
         "eligible": "Given the eligibility information of a clinical trial, judge whether the patient meets the "
                     "inclusion criteria and none of the exclusion criteria, so that the patient is eligible for the "
                     "trial"}
RERANK_PREFIX = ("<|im_start|>system\nJudge whether the Document meets the requirements based on the Query and the "
                 "Instruct provided. Note that the answer can only be \"yes\" or \"no\".<|im_end|>\n<|im_start|>user\n")
RERANK_SUFFIX = "<|im_end|>\n<|im_start|>assistant\n<think>\n\n</think>\n\n"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("kind", choices=["decision", "reranker"])
    ap.add_argument("model")
    ap.add_argument("name")
    ap.add_argument("--task", choices=list(TASKS))
    ap.add_argument("--years", nargs="+", default=["2021", "2022"])
    ap.add_argument("--limit", type=int, default=0, help="pilot: first N pairs per year")
    ap.add_argument("--tag", default="")
    ap.add_argument("--mem", type=float, default=0.9)
    ap.add_argument("--data", default=str(ROOT / "data/trec_ct"), help="data/trec_ct_partial for the speed pilot")
    args = ap.parse_args()
    DATA = Path(args.data)
    assert (args.kind == "reranker") == (args.task is not None)

    out_dir = ROOT / "runs/trec_ct" / f"{args.name}{args.tag}"
    out_dir.mkdir(parents=True, exist_ok=True)
    todo = [y for y in args.years if not (out_dir / f"{y}_scores.jsonl").exists()]
    if not todo:
        return

    import torch
    from safetensors import safe_open
    from vllm import LLM
    from vllm.config import PoolerConfig

    def output_rows(path: Path, ids):
        index = path / "model.safetensors.index.json"
        files = (json.loads(index.read_text())["weight_map"] if index.exists()
                 else {k: "model.safetensors" for k in safe_open(str(path / "model.safetensors"), "pt").keys()})
        key = (next((k for k in files if k.endswith("lm_head.weight")), None)
               or next(k for k in files if k.endswith("embed_tokens.weight")))
        with safe_open(str(path / files[key]), "pt") as f:
            return f.get_tensor(key)[ids].float(), key

    SETTINGS = dict(runner="pooling", convert="embed", dtype="bfloat16", max_model_len=MAX_TOKENS,
                    enable_prefix_caching=True, max_num_seqs=256, max_num_batched_tokens=8192, seed=0)
    if args.kind == "decision":
        sys.path.insert(0, str(ROOT / "release"))
        from screener import data  # noqa: F401  (puts ONEJEV on sys.path)
        from train import common
        model = Path(args.model) / "merged" / "adapter"
        renderer = common.load_bundle(str(model), load_model=False)
        enc = renderer.encode
        SETTINGS["mamba_ssm_cache_dtype"] = "bfloat16"
    else:
        from transformers import AutoTokenizer
        model = Path(args.model)
        tok = AutoTokenizer.from_pretrained(model)
        enc = lambda s: tok.encode(s, add_special_tokens=False)  # noqa: E731

    def render(row, trial):
        if args.kind == "decision":
            r = dict(row, state={"trial": trial})
            return common.render_example(r, renderer.render_prompt, 0)
        m = row  # meta row
        return (RERANK_PREFIX + f"<Instruct>: {TASKS[args.task]}\n<Query>: {trial}\n<Document>: {m['patient']}"
                + RERANK_SUFFIX)

    def encode(row, trial, stats):
        out = render(row, trial)
        prompt = out.prompt if args.kind == "decision" else out
        t = enc(prompt)
        if len(t) > MAX_TOKENS:   # cut the end of the trial text (criteria last) until the prompt fits
            stats["truncated"] += 1
            tt = enc(trial)
            tt = tt[:max(0, len(tt) - (len(t) - MAX_TOKENS) - 16)]
            dec = renderer.tokenizer.decode(tt) if args.kind == "decision" else tok.decode(tt)
            out = render(row, dec)
            t = enc(out.prompt if args.kind == "decision" else out)
            assert len(t) <= MAX_TOKENS, len(t)
        return {"prompt_token_ids": t}, (out.labels if args.kind == "decision" else ["yes", "no"])

    labels = None
    if args.kind == "decision":
        probe = json.loads(open(DATA / f"{todo[0]}.jsonl").readline())
        labels = common.render_example(probe, renderer.render_prompt, 0).labels
        ids = renderer.slot_ids[:len(labels)]
    else:
        ids = [enc(w) for w in ("yes", "no")]
        assert all(len(i) == 1 for i in ids), ids
        ids = [i[0] for i in ids]
    W, w_key = output_rows(model, ids)
    llm = LLM(model=str(model), gpu_memory_utilization=args.mem,
              pooler_config=PoolerConfig(seq_pooling_type="LAST", use_activation=False), **SETTINGS)

    for year in todo:
        meta = pd.DataFrame([json.loads(l) for l in open(DATA / f"{year}.meta.jsonl")])
        rows = ([json.loads(l) for l in open(DATA / f"{year}.jsonl")] if args.kind == "decision"
                else meta.to_dict("records"))
        if args.limit:
            rows, meta = rows[:args.limit], meta[:args.limit]
        stats = {"truncated": 0}
        prompts = []
        for r, m in zip(rows, meta.itertuples()):
            p, labs = encode(r, m.trial_text, stats)
            assert args.kind != "decision" or labs == labels
            prompts.append(p)
        if year == todo[0]:
            print((renderer.tokenizer if args.kind == "decision" else tok).decode(prompts[0]["prompt_token_ids"]),
                  flush=True)
        t0 = time.perf_counter()
        out = llm.embed(prompts, use_tqdm=False)
        h = torch.from_numpy(np.asarray([o.outputs.embedding for o in out], dtype=np.float32))
        P = torch.softmax(h @ W.T, -1).numpy()
        dt = time.perf_counter() - t0
        assert np.isfinite(P).all()
        res = meta[["topic", "trial", "label"]].copy()
        if args.kind == "decision":
            for j, lab in enumerate(labels):
                res[f"p_{lab.replace(' ', '_')}"] = P[:, j]
        else:
            res["p"] = P[:, 0]
        res.to_json(out_dir / f"{year}_scores.jsonl", orient="records", lines=True)
        ntok = sum(len(x["prompt_token_ids"]) for x in prompts)
        rec = {"name": args.name, "kind": args.kind, "model": str(model), "task": args.task, "year": year,
               "pairs": len(rows), "truncated": stats["truncated"], "seconds": round(dt, 1),
               "pairs_per_s": round(len(rows) / dt, 1), "prompt_tokens": ntok, "readout_weight": w_key,
               "gpu": torch.cuda.get_device_name(0), "vllm": __import__("vllm").__version__, **SETTINGS}
        with open(out_dir / "speed.jsonl", "a") as f:
            f.write(json.dumps(rec) + "\n")
        print(json.dumps(rec), flush=True)


if __name__ == "__main__":
    main()
