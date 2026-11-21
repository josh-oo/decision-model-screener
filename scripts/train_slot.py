"""Train a packed slot-readout decision model for vLLM's Qwen3_5ForSlotDecision (LoRA on a Qwen3.5 checkpoint).

  python scripts/train_slot.py --requests <request set> --model data/models/onejev-0.8b-slot --gpu 0 [--eval-only]

Format (scripts/slot_format.py): the review is the state, each article a noul question; the prompt is vLLM main's slot
prompt byte for byte. Packing (scripts/slot_packed.py): per forward one review prefix and up to --group-max of its
articles, each article continuing from a copy of the prefix state, so articles never see each other; the full-attention
layers use the served block-bidirectional mask, the Gated DeltaNet layers stay causal. Readout: softmax over the A/B
logits (fp32 LM head) at the last token of each article's question. Loss: cross-entropy + --brier x Brier (OneJev).
Training augmentation: option order swapped (no before yes) with --swap-prob; val always yes = A, as served.

Steps count articles: a step takes groups until it holds >= --step-articles articles (one epoch ~ articles / 64 steps).
Learning rate: linear warmup, cosine to 0 at the last step. Writes runs/<run>/: run_config.json, train_log.jsonl,
val_metrics.jsonl and val_scores/step-NNNNNN.jsonl (same columns and metric code as scripts/train_decision_model.py),
adapter-stepN/ at every eval step, merged/ (full model with modeling_overrides, ready for vLLM) at the end.
Records are never dropped from val; train articles whose prefix + question exceed --max-len are dropped and counted.
"""
import argparse, json, math, os, random, subprocess, sys, time
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data" / "processed" / "training"

ap = argparse.ArgumentParser()
ap.add_argument("--requests", required=True)
ap.add_argument("--model", required=True, help="model directory (config with modeling_overrides)")
ap.add_argument("--run", help="run directory name under runs/ (default: derived)")
ap.add_argument("--lr", type=float, default=2e-4)
ap.add_argument("--lora-r", type=int, default=16)
ap.add_argument("--lora-alpha", type=int, default=16)
ap.add_argument("--weight-decay", type=float, default=0.01)
ap.add_argument("--warmup-steps", type=int, default=60)
ap.add_argument("--epochs", type=float, default=1.0)
ap.add_argument("--step-articles", type=int, default=64)
ap.add_argument("--group-max", type=int, default=16, help="articles per packed forward in training")
ap.add_argument("--eval-group", type=int, default=32, help="articles per packed forward in val scoring")
ap.add_argument("--max-len", type=int, default=8192, help="prefix + question tokens; longer train articles are dropped")
ap.add_argument("--brier", type=float, default=1.0)
ap.add_argument("--swap-prob", type=float, default=0.5)
ap.add_argument("--eval-steps", default="422,844,1266,1758", help="plus step 0 and the last step")
ap.add_argument("--seed", type=int, default=1)
ap.add_argument("--gpu", default="1")
ap.add_argument("--no-track", action="store_true", help="do not log to the Trackio server")
ap.add_argument("--eval-only", action="store_true", help="score val at step 0 and stop")
ap.add_argument("--max-steps", type=int, default=0, help="stop early (smoke tests); the schedule is unchanged")
args = ap.parse_args()

os.environ["CUDA_DEVICE_ORDER"] = "PCI_BUS_ID"
os.environ["CUDA_VISIBLE_DEVICES"] = args.gpu
sys.path[:0] = [str(ROOT / "src"), str(ROOT / "scripts"), str(ROOT / "external" / "OneJev")]
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
import torch  # noqa: E402
from peft import LoraConfig, get_peft_model  # noqa: E402
from transformers import get_cosine_schedule_with_warmup  # noqa: E402
from train import common  # noqa: E402  (OneJev: model loading, LoRA target modules, slot token ids)
import slot_format as sf  # noqa: E402
from slot_packed import packed_hidden, slot_logits  # noqa: E402
from screening import metrics  # noqa: E402
import tracking  # noqa: E402

name = args.run or (f"{Path(args.model).name}__{args.requests.split('__')[-1]}__slot-packed__lora{args.lora_r}"
                    f"__seed{args.seed}")
RUN = ROOT / "runs" / name
if not args.eval_only:
    assert not (RUN / "train_log.jsonl").exists(), f"{RUN} already has a training log"
RUN.mkdir(parents=True, exist_ok=True)
print("run:", RUN, flush=True)
tracking.init(name, vars(args), enabled=not (args.no_track or args.eval_only))
random.seed(args.seed)
torch.manual_seed(args.seed)


def read_jsonl(p):
    with open(p) as f:
        return [json.loads(l) for l in f]


REQ = DATA / "requests" / args.requests
val_rows, val_meta = read_jsonl(REQ / "val.jsonl"), read_jsonl(REQ / "val.meta.jsonl")
needed = {(m["review_id"], m["record_id"]) for m in val_meta}
labels = {}
for line in open(DATA / "records.jsonl"):
    r = json.loads(line)
    if (r["review_id"], r["record_id"]) in needed:
        labels[r["review_id"], r["record_id"]] = (r["label_abstract"], r["label_final"])
assert len(labels) == len(needed)
INSTR = {r["questions"]["include"]["instructions"] for r in val_rows}
assert INSTR == {sf.INCLUDE}, "request set asks a different include question than slot_format.INCLUDE"

bundle = common.load_bundle(args.model, device="cuda:0", dtype="bfloat16", train=True)
tok, SLOTS = bundle.tokenizer, bundle.slot_ids[:2]
model = get_peft_model(bundle.model, LoraConfig(r=args.lora_r, lora_alpha=args.lora_alpha, lora_dropout=0.0, bias="none",
                                                target_modules=common.linear_projection_modules(bundle.model)))
params = [p for p in model.parameters() if p.requires_grad]
for p in params:
    p.data = p.data.float()
core, W = model.base_model.model.model, model.base_model.model.lm_head.weight
assert not W.requires_grad
print(f"trainable {sum(p.numel() for p in params) / 1e6:.2f}M parameters", flush=True)


def grouped(rows, meta, size, shuffle):
    """Groups of at most `size` row indices that share a review, in review order (or shuffled)."""
    by = defaultdict(list)
    for i, m in enumerate(meta):
        by[m["review_id"]].append(i)
    groups = []
    for rid, idx in by.items():
        idx = idx[:]
        if shuffle:
            random.shuffle(idx)
        groups += [idx[i:i + size] for i in range(0, len(idx), size)]
    if shuffle:
        random.shuffle(groups)
    return groups


def encode_group(rows, idx, swaps):
    review = rows[idx[0]]["state"]["review"]
    assert all(rows[i]["state"]["review"] == review for i in idx)
    sufs = [sf.render_suffix(sf.question(rows[i]["state"]["record"]), swap=s) for i, s in zip(idx, swaps)]
    return sf.encode(tok, sf.state(review), sufs)


def evaluate(step):
    model.eval()
    p = np.zeros(len(val_rows))
    t0 = time.time()
    with torch.no_grad(), torch.autocast("cuda", dtype=torch.bfloat16):
        for idx in grouped(val_rows, val_meta, args.eval_group, shuffle=False):
            pre, sufs = encode_group(val_rows, idx, [False] * len(idx))
            lg = slot_logits(packed_hidden(core, pre, sufs), W, SLOTS)
            p[idx] = torch.softmax(lg, -1)[:, 0].cpu().numpy()
    df = pd.DataFrame({"review_id": [m["review_id"] for m in val_meta], "record_id": [m["record_id"] for m in val_meta],
                       "p": p, "label_abstract": [labels[m["review_id"], m["record_id"]][0] for m in val_meta],
                       "label_final": [labels[m["review_id"], m["record_id"]][1] for m in val_meta]})
    out = {"step": step}
    for level in ("abstract", "final"):
        per = [m for _, g in df.groupby("review_id")
               if (m := metrics(g.sort_values(["p", "record_id"], ascending=[False, True])[f"label_{level}"].astype(int)))]
        mean = pd.DataFrame(per).mean() * 100
        for nm, key in (("MAP", "map"), ("WSS@95%", "wss95"), ("TNR@95%", "tnr95"), ("R@10%", "r10")):
            out[f"{key}_{level}"] = round(float(mean[nm]), 2)
        out[f"reviews_{level}"] = len(per)
    out["score_seconds"] = round(time.time() - t0, 1)
    (RUN / "val_scores").mkdir(exist_ok=True)
    df.to_json(RUN / "val_scores" / f"step-{step:06d}.jsonl", orient="records", lines=True)
    with open(RUN / "val_metrics.jsonl", "a") as f:
        f.write(json.dumps(out) + "\n")
    print("eval", json.dumps(out), flush=True)
    tracking.log({f"val/{k}": v for k, v in out.items() if k != "step"}, step=step)
    model.train()


if args.eval_only:
    evaluate(0)
    sys.exit()

train_rows, train_meta = read_jsonl(REQ / "train.jsonl"), read_jsonl(REQ / "train.meta.jsonl")
y = np.array([float(r["questions"]["include"]["label"]) for r in train_rows])
n_epoch_steps = math.ceil(len(train_rows) / args.step_articles)
total = int(round(n_epoch_steps * args.epochs))
EVAL = sorted({int(s) for s in args.eval_steps.split(",") if int(s) < total} | {total})
opt = torch.optim.AdamW(params, lr=args.lr, weight_decay=args.weight_decay, betas=(0.9, 0.95), eps=1e-8)
sched = get_cosine_schedule_with_warmup(opt, args.warmup_steps, total)
(RUN / "run_config.json").write_text(json.dumps({**vars(args), "run": name, "train_articles": len(train_rows),
    "val_records": len(val_rows), "steps": total, "eval_steps": EVAL, "slot_token_ids": SLOTS,
    "format": "scripts/slot_format.py", "packing": "scripts/slot_packed.py, block-bidirectional full attention"},
    indent=2))
(RUN / "pip_freeze.txt").write_text(subprocess.run([sys.executable, "-m", "pip", "freeze"], capture_output=True,
                                                   text=True).stdout)
if not args.max_steps:   # smoke tests skip the step-0 scoring
    evaluate(0)

step, dropped, epoch = 0, 0, 0
log = open(RUN / "train_log.jsonl", "a")
win = {"loss": 0.0, "ce": 0.0, "brier": 0.0, "acc": 0.0, "n": 0, "tokens": 0, "t": time.time()}
model.train()
while step < total:
    groups = grouped(train_rows, train_meta, args.group_max, shuffle=True)
    gi = 0
    while gi < len(groups) and step < total:
        step_groups, n_art = [], 0
        while gi < len(groups) and n_art < args.step_articles:
            step_groups.append(groups[gi]); n_art += len(groups[gi]); gi += 1
        for idx in step_groups:
            swaps = [random.random() < args.swap_prob for _ in idx]
            pre, sufs = encode_group(train_rows, idx, swaps)
            keep = [j for j, s in enumerate(sufs) if len(pre) + len(s) <= args.max_len]
            dropped += len(idx) - len(keep)
            if not keep:
                continue
            idx, swaps, sufs = [idx[j] for j in keep], [swaps[j] for j in keep], [sufs[j] for j in keep]
            with torch.autocast("cuda", dtype=torch.bfloat16):
                lg = slot_logits(packed_hidden(core, pre, sufs), W, SLOTS)
            yes = torch.tensor(y[idx], dtype=torch.float32, device="cuda:0")
            sw = torch.tensor(swaps, device="cuda:0")
            tgt = torch.stack([torch.where(sw, 1 - yes, yes), torch.where(sw, yes, 1 - yes)], -1)   # [n, (A, B)]
            logp = torch.log_softmax(lg, -1)
            ce = -(tgt * logp).sum(-1)
            brier = ((logp.exp() - tgt) ** 2).sum(-1)
            loss = (ce + args.brier * brier).sum() / n_art
            loss.backward()
            win["loss"] += loss.item(); win["ce"] += ce.sum().item() / n_art; win["brier"] += brier.sum().item() / n_art
            win["acc"] += (lg.argmax(-1) == tgt.argmax(-1)).float().sum().item() / n_art
            win["tokens"] += len(pre) + sum(map(len, sufs))
        gnorm = torch.nn.utils.clip_grad_norm_(params, 1.0).item()
        opt.step(); sched.step(); opt.zero_grad(set_to_none=True)
        step += 1; win["n"] += 1
        if step % 20 == 0 or step == total or step <= 3:
            dt = time.time() - win["t"]; n = win["n"]
            rec = {"step": step, "epoch": epoch, "loss": win["loss"] / n, "ce": win["ce"] / n, "brier": win["brier"] / n,
                   "acc": win["acc"] / n, "grad_norm": gnorm, "lr": sched.get_last_lr()[0], "sec_per_step": dt / n,
                   "tokens_per_s": win["tokens"] / dt, "dropped": dropped,
                   "peak_mem_gb": torch.cuda.max_memory_allocated() / 2**30}
            log.write(json.dumps(rec) + "\n"); log.flush()
            tracking.log({f"train/{k}": v for k, v in rec.items() if k != "step"}, step=step)
            print(f"step {step}/{total} loss {rec['loss']:.4f} acc {rec['acc']:.3f} lr {rec['lr']:.2e} "
                  f"{rec['sec_per_step']:.2f}s/step {rec['tokens_per_s']:.0f} tok/s mem {rec['peak_mem_gb']:.1f}G "
                  f"eta {(total - step) * rec['sec_per_step'] / 3600:.1f}h", flush=True)
            win = {"loss": 0.0, "ce": 0.0, "brier": 0.0, "acc": 0.0, "n": 0, "tokens": 0, "t": time.time()}
        if step in EVAL:
            model.save_pretrained(str(RUN / f"adapter-step{step}"))
            evaluate(step)
        if args.max_steps and step >= args.max_steps:
            print("stopped at --max-steps", flush=True)
            tracking.finish()
            sys.exit()
    epoch += 1
log.close()

# Merged full model for vLLM (Qwen3_5ForSlotDecision): base weights + LoRA, the base folder's config and tokenizer.
merged = model.merge_and_unload()
out = RUN / "merged"
merged.save_pretrained(str(out), safe_serialization=True)
tok.save_pretrained(str(out))
tracking.finish()
print("done; merged text model in", out, "(dropped train articles:", dropped, ")", flush=True)
