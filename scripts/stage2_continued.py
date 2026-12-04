"""Stage 2 with the stage-1 adapter continued instead of merged + a new adapter (user, 2026-11-29: check whether the
simpler variant works as well, for a clearer paper). One factor changed against the final 0.8B
(runs/final/0.8B_cochrane_lr0.0001_dta_seed<s>): stage 2 trains the stage-1 LoRA further on the base OneJev-0.8B
instead of a new LoRA on the merged stage-1 model. Same seed (same row order), data (dta), lr 1e-4, warmup 10%,
cosine to 0, last step; val scored at the end by release/screener/model.train as for the final runs.

How: release/screener/model.train runs OneJev's train.sft unchanged; sft.main creates its LoRA with
peft.get_peft_model, which is replaced here by loading the stage-1 adapter as trainable (same rank, alpha and target
modules; checked). The optimizer state and schedule start fresh, as in the current stage 2.

Since 2026-11-29 (user) this is the recipe for every size (FINDINGS 45, paper/NOTES.md decision log).

  CUDA_VISIBLE_DEVICES=0 SCREENER_DATA=data/release SCREENER_RUNS=runs/final .venv/bin/python scripts/stage2_continued.py --size 0.8B --seed 1 [--lr2 5e-5] [--pilot]
Writes runs/final/<size>_cochrane_lr0.0001_<data>[_lr<lr2>]_cont_seed<s>/ (adapter on the base model; merged/adapter for vLLM).
"""
import argparse, json, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "release"))
from screener import RUNS, model  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("--seed", type=int, required=True)
ap.add_argument("--size", default="0.8B", choices=["0.8B", "4B", "9B"])
ap.add_argument("--lr2", type=float, default=1e-4, help="stage-2 learning rate (ablation: 5e-5)")
ap.add_argument("--pilot", action="store_true", help="5 steps, 256 val records")
ap.add_argument("--data", default="dta", help="stage-2 rows (ablation 2026-12-01: dta_trec = dta + TREC CT 2021, "
                "scripts/trec_ct_train_rows.py)")
a = ap.parse_args()

stage1 = RUNS / f"{a.size}_cochrane_lr0.0001_seed{a.seed}" / "adapter"
lr2_tag = "" if a.lr2 == 1e-4 else f"_lr{a.lr2:g}"
name = f"{a.size}_cochrane_lr0.0001_{a.data}{lr2_tag}_cont_seed{a.seed}" + ("_pilot" if a.pilot else "")
base = model.base_model(a.size)

import peft  # noqa: E402
from peft import PeftModel  # noqa: E402


def continue_adapter(m, cfg, *args, **kw):
    saved = json.loads((stage1 / "adapter_config.json").read_text())
    assert (saved["r"], saved["lora_alpha"], saved["lora_dropout"]) == (cfg.r, cfg.lora_alpha, cfg.lora_dropout)
    # peft saves the module kinds (short names); sft passes full paths
    assert set(saved["target_modules"]) == {t.split(".")[-1] for t in cfg.target_modules}, "target modules differ"
    pm = PeftModel.from_pretrained(m, str(stage1), is_trainable=True)
    n_lora = sum(1 for n, _ in pm.named_modules() if n.endswith("lora_A.default"))
    assert n_lora == len(cfg.target_modules), (n_lora, len(cfg.target_modules))
    nb = sum(float(p.detach().float().norm()) for n, p in pm.named_parameters() if "lora_B" in n)
    print(f"continued stage-1 adapter {stage1} (sum of lora_B norms {nb:.2f}; a new adapter starts at 0)", flush=True)
    return pm


peft.get_peft_model = continue_adapter   # sft.main imports it from peft at call time
kw = dict(max_steps=5, val_limit=256) if a.pilot else {}
val = model.train(name, base, a.data, lr=a.lr2, warmup_frac=0.1, seed=a.seed, gradient_checkpointing=a.size != "0.8B", **kw)
(RUNS / name / "stage1_adapter.txt").write_text(str(stage1) + "\n")
print(json.dumps({k: (float(v) if k != "step" else v) for k, v in val.items()}))
if not a.pilot:
    print("merged:", model.merge(name, base))
