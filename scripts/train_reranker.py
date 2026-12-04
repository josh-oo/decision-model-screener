"""Fine-tune Qwen3-Reranker-0.6B with our recipe (paper/NOTES.md, "Why a decision model", control 2): the
equal-size, equal-data control. Same rows, stages, loss and hyperparameters as our models (release/screener/model.py
train(), release/notebooks/2_train.ipynb); only the start weights and the input format differ.

What is the same as our models:
- data: stage 1 rows/cochrane (166,609 rows), then stage 2 rows/dta (14,238 rows), one epoch each, the last step is
  the model (nothing chosen on val). Stage 2 continues the stage-1 LoRA adapter on the base model (no merge between
  the stages; the recipe since 2026-11-29, FINDINGS 45), with a fresh optimizer and schedule
- gradient checkpointing for 4B and 8B (as our 4B and 9B)
- LoRA r16 / alpha 16 / dropout 0 on every linear projection (q,k,v,o,gate,up,down; LM head frozen), adapter in fp32,
  bf16 autocast; AdamW betas (0.9, 0.95), eps 1e-8, weight decay 0.01, grad clip 1.0; lr 1e-4 in both stages,
  cosine to 0, warmup 3% (stage 1) / 10% (stage 2)
- steps: length-bucketed micro-batches of at most 16,384 padded tokens and 64 rows, in shuffled order, a step takes
  micro-batches until it holds at least 64 rows (OneJev sft.plan_steps); rows over 8,192 tokens are dropped from
  training (logged; OneJev does the same)
- loss: OneJev's slot loss over the two answers, cross-entropy + 1.0 x Brier against the row's target {yes, no}
What differs (the point of the control):
- start weights Qwen/Qwen3-Reranker-0.6B; input in the reranker's model-card format with the same TASK instruction
  as the zero-shot baseline (scripts/score_baseline_vllm.py); P = softmax over the "yes"/"no" logits at the last token
- no augmentation (OneJev shuffles the option order and state layout; the reranker format has neither)

  CUDA_VISIBLE_DEVICES=0 .venv/bin/python scripts/train_reranker.py --size 0.6B --seed 1 [--pilot]
Writes runs/reranker_ft/qwen3-reranker-<size>-ft_seed<s>/{stage1/adapter, stage2cont/{adapter,merged}}; score with
scripts/score_baseline_vllm.py reranker runs/reranker_ft/<run>/stage2cont/merged qwen3-reranker-<size>-ft-cont_seed<s>.
(stage2/ in the 0.6B seed 1-2 runs: the earlier merge + new adapter variant, FINDINGS 45.)
"""
import argparse, json, math, random, sys, time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
from score_baseline_vllm import RERANK_PREFIX, RERANK_SUFFIX, TASK  # noqa: E402
from score_trec_ct import TASKS as TREC_TASKS  # noqa: E402

ROWS = ROOT / "data/release/rows"
MAX_LEN, BATCH_TOKENS, MAX_ROWS, STEP_ROWS = 8192, 16384, 64, 64


def render(row):
    if row.get("source") == "trec_ct":   # TREC CT ablation (2026-12-01): as scored by scripts/score_trec_ct.py
        patient = row["question"]["instructions"].split("Patient:\n", 1)[1].rsplit("\n\nWhich of the options", 1)[0]
        return (RERANK_PREFIX + f"<Instruct>: {TREC_TASKS['eligible']}\n<Query>: {row['state']['trial']}\n"
                f"<Document>: {patient}" + RERANK_SUFFIX)
    criteria = row["state"]["review"]["criteria"]
    rec = json.loads(row["question"]["instructions"].split("Record:\n", 1)[1])
    title, abstract = (rec.get("title") or "").strip(), (rec.get("abstract") or "").strip()
    record = f"{title}\n{abstract}" if abstract else title
    return RERANK_PREFIX + f"<Instruct>: {TASK}\n<Query>: {criteria}\n<Document>: {record}" + RERANK_SUFFIX


def plan(lengths, seed):
    """Micro-batches of length-sorted rows (<= BATCH_TOKENS padded, <= MAX_ROWS), shuffled, grouped into steps of
    >= STEP_ROWS rows."""
    order = sorted(range(len(lengths)), key=lambda i: lengths[i])
    mbs, cur = [], []
    for i in order:
        if cur and (len(cur) + 1 > MAX_ROWS or (len(cur) + 1) * lengths[i] > BATCH_TOKENS):
            mbs.append(cur); cur = []
        cur.append(i)
    if cur:
        mbs.append(cur)
    random.Random(seed).shuffle(mbs)
    steps, cur, n = [], [], 0
    for mb in mbs:
        cur.append(mb); n += len(mb)
        if n >= STEP_ROWS:
            steps.append(cur); cur, n = [], 0
    if cur:
        steps.append(cur)
    return steps


def train_stage(start, data, out, *, lr, warmup_frac, seed, init_adapter=None, ckpt=False, max_steps=0, limit=0):
    """LoRA training of one stage on `start`; a new adapter, or `init_adapter` trained further. Saves out/adapter;
    the final stage (init_adapter set) also saves out/merged (base + adapter) for vLLM."""
    import torch
    from peft import LoraConfig, PeftModel, get_peft_model
    from transformers import AutoModelForCausalLM, AutoTokenizer, get_cosine_schedule_with_warmup

    if (out / "adapter" / "adapter_config.json").exists():
        print(f"{out} done"); return out
    out.mkdir(parents=True, exist_ok=True)
    tok = AutoTokenizer.from_pretrained(start)
    yes, no = (tok.encode(w, add_special_tokens=False) for w in ("yes", "no"))
    assert len(yes) == len(no) == 1
    rows = [json.loads(l) for l in open(ROWS / data / "train.jsonl")]
    if limit:
        rows = random.Random(seed).sample(rows, limit)
    ids = tok([render(r) for r in rows], add_special_tokens=False)["input_ids"]
    keep = [i for i, t in enumerate(ids) if len(t) <= MAX_LEN]
    dropped = len(rows) - len(keep)
    ids = [ids[i] for i in keep]
    def yes_no(t):   # TREC CT rows (3 options): yes = eligible, the screening analogue (fixed before training)
        return [t["yes"], t["no"]] if "yes" in t else [t.get("eligible", 0.0), 1.0 - t.get("eligible", 0.0)]
    tgt = torch.tensor([yes_no(rows[i]["target"]) for i in keep], dtype=torch.float32)
    steps = plan([len(t) for t in ids], seed)
    if max_steps:
        steps = steps[:max_steps]
    warmup = max(1, round(warmup_frac * len(steps)))
    print(f"{data}: {len(ids):,} rows ({dropped} dropped over {MAX_LEN} tokens), {len(steps)} steps, warmup {warmup}",
          flush=True)

    torch.manual_seed(seed)
    model = AutoModelForCausalLM.from_pretrained(start, dtype=torch.bfloat16, attn_implementation="sdpa").cuda()
    if ckpt:
        model.gradient_checkpointing_enable(gradient_checkpointing_kwargs={"use_reentrant": False})
        model.config.use_cache = False
    targets = [n for n, m in model.named_modules() if type(m) is torch.nn.Linear and "proj" in n.split(".")[-1]]
    if init_adapter:
        model = PeftModel.from_pretrained(model, str(init_adapter), is_trainable=True)
        n_lora = sum(1 for n, _ in model.named_modules() if n.endswith("lora_A.default"))
        assert n_lora == len(targets), (n_lora, len(targets))
        print(f"continued {init_adapter}", flush=True)
    else:
        model = get_peft_model(model, LoraConfig(r=16, lora_alpha=16, lora_dropout=0.0, bias="none",
                                                 task_type="CAUSAL_LM", target_modules=targets))
    for p in model.parameters():
        if p.requires_grad:
            p.data = p.data.float()
    params = [p for p in model.parameters() if p.requires_grad]
    opt = torch.optim.AdamW(params, lr=lr, weight_decay=0.01, betas=(0.9, 0.95), eps=1e-8)
    sched = get_cosine_schedule_with_warmup(opt, warmup, len(steps))
    inner = model.base_model.model.model            # Qwen3Model with the LoRA layers
    W = model.base_model.model.lm_head.weight[[yes[0], no[0]]].detach().float()   # frozen readout rows
    pad = tok.pad_token_id
    model.train()
    log, t0, win = open(out / "log.jsonl", "a"), time.time(), []
    for s, step in enumerate(steps):
        n_rows = sum(len(mb) for mb in step)
        agg = torch.zeros(3, device="cuda")
        for mb in step:
            L = max(len(ids[i]) for i in mb)
            x = torch.full((len(mb), L), pad, dtype=torch.long)
            m = torch.zeros((len(mb), L), dtype=torch.long)
            for j, i in enumerate(mb):          # right padding: the readout is at each row's last real token
                x[j, :len(ids[i])] = torch.tensor(ids[i]); m[j, :len(ids[i])] = 1
            x, m = x.cuda(), m.cuda()
            with torch.autocast("cuda", dtype=torch.bfloat16):
                h = inner(input_ids=x, attention_mask=m, use_cache=False).last_hidden_state
            last = h[torch.arange(len(mb), device="cuda"), m.sum(1) - 1].float()
            lp = torch.log_softmax(last @ W.T, -1)
            t = tgt[mb].cuda()
            ce = -(t * lp).sum(1)
            brier = ((lp.exp() - t) ** 2).sum(1)
            loss = (ce + brier).sum() / n_rows
            loss.backward()
            agg += torch.stack([loss.detach() * n_rows, ce.sum().detach(), ((lp[:, 0] > lp[:, 1]).float()
                                                                            == (t[:, 0] > 0.5).float()).sum()])
            del h, last, lp, loss
        gn = torch.nn.utils.clip_grad_norm_(params, 1.0)
        opt.step(); sched.step(); opt.zero_grad(set_to_none=True)
        win.append([*(agg / n_rows).tolist(), float(gn)])
        if (s + 1) % 20 == 0 or s + 1 == len(steps):
            a = [sum(v[k] for v in win) / len(win) for k in range(4)]
            rec = {"step": s + 1, "steps": len(steps), "loss": round(a[0], 4), "ce": round(a[1], 4),
                   "acc": round(a[2], 4), "grad_norm": round(a[3], 3), "lr": sched.get_last_lr()[0],
                   "elapsed_s": round(time.time() - t0), "peak_mem_gb": round(torch.cuda.max_memory_allocated() / 2**30, 1)}
            log.write(json.dumps(rec) + "\n"); log.flush(); print(rec, flush=True); win = []
    log.write(json.dumps({"event": "done", "steps": len(steps), "rows": len(ids), "dropped": dropped,
                          "elapsed_s": round(time.time() - t0)}) + "\n"); log.close()
    model.save_pretrained(out / "adapter")
    if init_adapter:
        merged = model.merge_and_unload().to(torch.bfloat16)
        merged.save_pretrained(out / "merged"); tok.save_pretrained(out / "merged")
        del merged
    del model, opt; torch.cuda.empty_cache()
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, required=True)
    ap.add_argument("--size", default="0.6B", choices=["0.6B", "4B", "8B"])
    ap.add_argument("--pilot", action="store_true", help="2,000 rows and 20 steps per stage, to runs/reranker_ft/pilot")
    ap.add_argument("--stage2", default="dta", help="stage-2 rows; anything but dta continues the stage-1 adapter of "
                    "the matching dta run (ablation 2026-12-01: dta_trec)")
    a = ap.parse_args()
    tag = "" if a.stage2 == "dta" else f"-{a.stage2}"
    name = f"pilot-{a.size.lower()}{tag}" if a.pilot else f"qwen3-reranker-{a.size.lower()}-ft{tag}_seed{a.seed}"
    run = ROOT / "runs/reranker_ft" / name
    base = ROOT / f"data/models/Qwen3-Reranker-{a.size}"
    meta = json.loads((ROOT / f"data/models/_meta/Qwen3-Reranker-{a.size}.json").read_text())
    run.mkdir(parents=True, exist_ok=True)
    (run / "args.json").write_text(json.dumps({"base": meta["id"], "revision": meta["sha"], "seed": a.seed,
                                               "stage1": "cochrane", "stage2": f"{a.stage2}, continued adapter",
                                               "lr": 1e-4},
                                              indent=1))
    kw = dict(seed=a.seed, ckpt=a.size != "0.6B", max_steps=20 if a.pilot else 0, limit=2000 if a.pilot else 0)
    s1_dir = run / "stage1"
    if a.stage2 != "dta" and not a.pilot:   # same stage 1 as the dta run of this seed (one factor: the stage-2 data)
        s1_dir = ROOT / "runs/reranker_ft" / f"qwen3-reranker-{a.size.lower()}-ft_seed{a.seed}" / "stage1"
        assert (s1_dir / "adapter" / "adapter_config.json").exists(), s1_dir
    s1 = train_stage(base, "cochrane", s1_dir, lr=1e-4, warmup_frac=0.03, **kw)
    s2 = train_stage(base, a.stage2, run / "stage2cont", lr=1e-4, warmup_frac=0.1, init_adapter=s1 / "adapter", **kw)
    # for scripts/score_baseline_vllm.py, which records model id and revision from data/models/_meta/<dir name>.json
    (s2 / "merged" / "_meta.json").write_text(json.dumps({"id": f"{meta['id']} + {name} (continued adapter)",
                                                          "sha": meta["sha"]}))


if __name__ == "__main__":
    main()
