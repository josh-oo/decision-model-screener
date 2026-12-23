"""Training (OneJev's train.sft, unchanged), scoring and merging of slot-readout decision models."""
import json
import shutil
import time
from contextlib import contextmanager, nullcontext
from pathlib import Path

import numpy as np
import pandas as pd

from . import DATA, RUNS
from .data import read
from .metrics import summary

BASE_MODELS = {
    "0.8B": ("OmniJev/OneJev-0.8B", "c02e305b430b56c1e82f9675ba8c293a22646891"),
    "4B": ("OmniJev/OneJev-4B", "c5ab4dae8d9e3c12cf060db2c6487c08851fed06"),
    "9B": ("OmniJev/OneJev-9B", "da3299f5c93868150ef4aecaf278098f0c3bd448"),
}


def base_model(size: str) -> str:
    from huggingface_hub import snapshot_download
    repo, revision = BASE_MODELS[size]
    return snapshot_download(repo, revision=revision)


def load(model: str, adapter: str | Path | None = None, device: str = "cuda:0", merge: bool = True):
    """merge=False keeps the LoRA adapter separate, as during training and its val scoring: merging it into bf16
    weights rounds the LoRA update and changes P(include) by up to ~0.09."""
    from train import common
    bundle = common.load_bundle(str(model), device=device, dtype="bfloat16")
    if adapter:
        from peft import PeftModel
        bundle.model = PeftModel.from_pretrained(bundle.model, str(adapter))
        if merge:
            bundle.model = bundle.model.merge_and_unload()
    bundle.model.eval()
    return bundle


@contextmanager
def fp32_readout(model):
    """Compute the output layer (lm_head) in fp32 while scoring; the rest of the model stays in bf16.

    In bf16 the A/B logits (about 10-20) are rounded to steps of 0.0625-0.125, so P(include) takes only ~200 distinct
    values on the 27,870 val records and ties of hundreds of records change MAP by up to 4 points.
    Training is unchanged: only the readout at scoring time is computed more precisely."""
    import torch
    head = model.get_output_embeddings()
    weight = head.weight.detach().float()
    bias = None if getattr(head, "bias", None) is None else head.bias.detach().float()

    def forward(x):
        with torch.autocast("cuda", enabled=False):
            return torch.nn.functional.linear(x.float(), weight, bias)

    head.forward = forward
    try:
        yield
    finally:
        del head.forward  # back to the class's own forward
        del weight


def score(bundle, rows: list, device: str = "cuda:0", batch_tokens: int = 32768, fp32: bool = True,
          logp: bool = False) -> np.ndarray:
    """P(include) for every row: softmax over the A/B letter logits at the last token, as OneJev trains it.
    logp=True returns the log-softmax over the slots instead, shape (rows, 2) as [yes, no]."""
    import torch
    from train import common
    with torch.autocast("cuda", dtype=torch.bfloat16), (fp32_readout(bundle.model) if fp32 else nullcontext()):
        scored = common.collect_slot_logits(bundle, rows, max_len=10**6, batch_tokens=batch_tokens, max_rows=64,
                                            device=device, quiet=True)
    assert sorted(s.idx for s in scored) == list(range(len(rows))), "rows were skipped"
    lp = np.zeros((len(rows), 2))
    for s in scored:
        assert s.labels == ["yes", "no"]
        lp[s.idx] = torch.log_softmax(torch.tensor(s.logits, dtype=torch.float32), -1).numpy()
    return lp if logp else np.exp(lp[:, 0])


def load_run(run: str, device: str = "cuda:0", merge: bool = True):
    """A trained run: its start model (from OneJev's args.json) plus its final adapter."""
    start = Path(json.loads((RUNS / run / "args.json").read_text())["model"])
    return load(start if start.is_absolute() else RUNS.parent / start, RUNS / run / "adapter", device, merge)


def score_split(bundle, data: str, split: str, out: Path, device: str = "cuda:0") -> pd.DataFrame:
    """Score every record of a benchmark split and write review_id, record_id, p and both labels."""
    assert not out.exists(), f"{out} exists"
    rows = read(DATA / "rows" / data / f"{split}.jsonl")
    meta = pd.DataFrame(read(DATA / "rows" / data / f"{split}.meta.jsonl"))
    t0 = time.time()
    meta.insert(2, "p", score(bundle, rows, device))
    print(f"{split}: {len(rows):,} records in {time.time() - t0:.0f} s")
    out.parent.mkdir(parents=True, exist_ok=True)
    meta.drop(columns="label_source").to_json(out, orient="records", lines=True)
    return meta


def score_cached(bundle, rows: list, out: Path, chunk: int = 10_000, device: str = "cuda:0") -> dict:
    """{row id: P(include)} for many rows, each chunk cached on disk so an interrupted run resumes."""
    parts = out.with_suffix(".parts")
    parts.mkdir(parents=True, exist_ok=True)
    for c0 in range(0, len(rows), chunk):
        part = parts / f"{c0:07d}.jsonl"
        if not part.exists():
            p = score(bundle, rows[c0:c0 + chunk], device)
            part.with_suffix(".tmp").write_text("".join(json.dumps({"id": r["id"], "p": float(q)}) + "\n"
                                                        for r, q in zip(rows[c0:c0 + chunk], p)))
            part.with_suffix(".tmp").rename(part)
            print(f"rows {c0:,}-{c0 + len(p):,} scored", flush=True)
    scores = {r["id"]: r["p"] for part in sorted(parts.glob("*.jsonl")) for r in read(part)}
    assert len(scores) == len(rows)
    out.write_text("".join(json.dumps({"id": k, "p": v}) + "\n" for k, v in scores.items()))
    return scores


def merge(run: str, model: str, adapter: str | None = "adapter") -> Path:
    """Merge a run's LoRA adapter into its base model, which is what vLLM serves. adapter=None exports the base model."""
    out = RUNS / run / "merged" / (adapter or "adapter")
    if not (out / "config.json").exists():
        bundle = load(model, RUNS / run / adapter if adapter else None, device="cpu")
        bundle.model.save_pretrained(str(out), safe_serialization=True)
        bundle.tokenizer.save_pretrained(str(out))
        if (Path(model) / "chat_template.jinja").exists():
            shutil.copy(Path(model) / "chat_template.jinja", out / "chat_template.jinja")
    return out


def train(name: str, model: str, data: str, *, lr: float, warmup_frac: float, seed: int,
          gradient_checkpointing: bool, save_every: int = 100_000, max_steps: int = 0, val_limit: int = 0,
          eval_every: int = 100_000, device: str = "cuda:0", epochs: int = 1, adapter: Path | None = None) -> dict:
    """One epoch of LoRA training on rows/<data>/train.jsonl, then the val reviews are scored with the final weights
    (and every `eval_every` steps, for watching the run; the reported model is always the last step).
    `adapter`: continue training this LoRA adapter (stage 2) instead of starting a new one.
    `epochs` > 1 only for the step-matched ablation (with `max_steps`, the cosine schedule ends at max_steps).

    Fixed for every stage and size: LoRA r16 / alpha 16 / dropout 0 on all linear projections, AdamW with weight
    decay 0.01, cosine schedule to 0, steps of at least 64 rows (16,384 padded tokens per micro-batch), OneJev's loss
    (cross-entropy + Brier) and augmentation (option order, state layout)."""
    import torch
    from train import sft

    run = RUNS / name
    if (run / "adapter").exists():
        print(f"{name} is already trained")
        return json.loads((run / "val_metrics.jsonl").read_text().splitlines()[-1])
    assert not run.exists(), f"{run} holds an unfinished run: move it away first"
    val_rows = read(DATA / "rows" / "benchmark" / "val.jsonl")
    val_meta = pd.DataFrame(read(DATA / "rows" / "benchmark" / "val.meta.jsonl"))
    if val_limit:
        val_rows, val_meta = val_rows[:val_limit], val_meta[:val_limit]
    result = {}

    # val loss = OneJev's training loss (sft.slot_loss: CE + 1.0 * Brier over the two slots, mean over rows), against
    # the same `target` field the train rows carry, so train/loss and val/loss can be compared for overfitting.
    # Unlike training: val is ~1.5% includes (train is balanced) and is read out without augmentation, so the
    # level differs from train/loss; watch the trend over steps.
    val_target = np.array([[r["target"]["yes"], r["target"]["no"]] for r in val_rows])

    def score_val(model, bundle, eval_sets, a, rank, world, step, logf, is_main):
        model.eval()
        lp = score(bundle, val_rows, device, logp=True)
        ce = -(val_target * lp).sum(1)
        brier = ((np.exp(lp) - val_target) ** 2).sum(1)
        scores = val_meta.drop(columns="label_source")
        scores.insert(2, "p", np.exp(lp[:, 0]))
        (run / "val_scores").mkdir(exist_ok=True)
        scores.to_json(run / "val_scores" / f"step-{step:06d}.jsonl", orient="records", lines=True)
        table = summary(scores)
        result.update(step=step, loss=(ce + brier).mean(), ce=ce.mean(), brier=brier.mean(),
                      **{f"{m} {lvl}": table.loc[lvl, m] for lvl in table.index for m in table.columns})
        with open(run / "val_metrics.jsonl", "a") as f:
            f.write(json.dumps({k: float(v) if k != "step" else v for k, v in result.items()}) + "\n")
        torch.cuda.empty_cache()
        model.train()

    sft.run_evals = score_val
    sft.load_eval_rows = lambda path, limit=0: []
    argv = ["--model", str(model), "--train", str(DATA / "rows" / data / "train.jsonl"), "--name", name,
            "--runs-dir", str(RUNS), "--device", device, "--lr", str(lr), "--epochs", str(epochs), "--max-len", "8192",
            "--batch-tokens", "16384", "--max-rows", "64", "--accum-rows", "64", "--lora-r", "16", "--lora-alpha",
            "16", "--lora-dropout", "0", "--weight-decay", "0.01", "--warmup-frac", str(warmup_frac), "--seed",
            str(seed), "--log-every", "20", "--lora-autocast", "--save-every", str(save_every),
            "--eval", "val=unused", "--eval-every", str(eval_every)]
    if not gradient_checkpointing:
        argv.append("--no-gradient-checkpointing")
    if max_steps:
        argv += ["--max-steps", str(max_steps)]
    import peft
    new_adapter = peft.get_peft_model
    if adapter:
        peft.get_peft_model = lambda m, cfg, *a, **kw: peft.PeftModel.from_pretrained(m, str(adapter), is_trainable=True)
    try:
        assert sft.main(argv) == 0
    finally:
        peft.get_peft_model = new_adapter
    return result
