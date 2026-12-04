"""Upload one final adapter to its own private HF model repo (user, 2026-11-29): josh-oo/screener-<size>.

The adapter is the single LoRA trained through both stages (continued adapter, FINDINGS 45) on OneJev-<size>; it works
only on that base at the pinned revision (not on Qwen/Qwen3.5-*). The upload folder runs/hf_upload/<size>/ gets the
adapter files with base_model_name_or_path set to the hub id + revision (was a local cache path), args.json,
val_metrics.jsonl and a model card. Repos are created private (double-blind review); no merged weights.

  set -a; . ./.env; set +a; .venv/bin/python scripts/hf_upload_adapters.py --size 0.8B --run 0.8B_cochrane_lr0.0001_dta_cont_seed1 [--dry-run]

--title (user, 2026-12-03): the review-title variant (runs/title, input = review title + criteria, data/release_title)
goes to josh-oo/screener-<size>-title, private, seed 1, with the card's input description changed accordingly.
"""
import argparse, glob, json, shutil, sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "release"))
from screener.metrics import per_review  # noqa: E402
from screener.model import BASE_MODELS  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("--size", required=True, choices=list(BASE_MODELS))
ap.add_argument("--run", required=True)
ap.add_argument("--repo", default=None)
ap.add_argument("--dry-run", action="store_true")
ap.add_argument("--title", action="store_true", help="review-title variant: runs/title -> josh-oo/screener-<size>-title")
a = ap.parse_args()
repo = a.repo or f"josh-oo/screener-{a.size}" + ("-title" if a.title else "")
base_id, base_rev = BASE_MODELS[a.size]
run = ROOT / ("runs/title" if a.title else "runs/final") / a.run
src = run / "adapter"
assert (src / "adapter_model.safetensors").exists(), src
out = ROOT / "runs/hf_upload" / (a.size + ("-title" if a.title else ""))
if out.exists():
    shutil.rmtree(out)
out.mkdir(parents=True)
for f in src.iterdir():
    if f.name != "README.md":
        shutil.copy(f, out / f.name)
cfg = json.loads((out / "adapter_config.json").read_text())
assert base_rev in cfg["base_model_name_or_path"], cfg["base_model_name_or_path"]   # trained on exactly this base
cfg["base_model_name_or_path"], cfg["revision"] = base_id, base_rev
(out / "adapter_config.json").write_text(json.dumps(cfg, indent=2))
for f in ("args.json", "val_metrics.jsonl", "stage1_adapter.txt"):
    if (run / f).exists():
        shutil.copy(run / f, out / f)

val = per_review(pd.read_json(sorted(glob.glob(str(run / "val_scores/step-*.jsonl")))[-1], lines=True))
m = val.groupby(["level", "metric"]).value.mean()
state = ('{{"review": {{"title": "<review title>", "criteria": "<criteria text>"}}}}' if a.title
         else '{{"review": {{"criteria": "<criteria text>"}}}}').format()
variant = ("\n\n**Variant with the review title:** the review state holds the review's title before its criteria, in "
           "training (both stages) and in use. Otherwise identical to `josh-oo/screener-" + a.size + "`.") if a.title else ""
seeds = "seed 1 of 3 (not selected; the paper reports the mean over 3 seeds)" if a.size == "0.8B" else "seed 1 (one seed)"
card = f"""---
base_model: {base_id}
base_model_relation: adapter
library_name: peft
license: apache-2.0
tags: [lora, systematic-review, screening, decision-model]
---

# Screening decision model, {a.size} (LoRA adapter)

LoRA adapter for title/abstract screening in systematic reviews: given a review's selection criteria and one record
(title and abstract), the model returns P(include); a review's records are ranked by it. Private until the paper's
review is over.{variant}

**Base model: [`{base_id}`](https://huggingface.co/{base_id}) at revision `{base_rev}`** (a Qwen3.5 decision model).
The adapter does not work on `Qwen/Qwen3.5-{a.size}`.

## Training

One LoRA (r 16, alpha 16, dropout 0, all linear projections) trained through two stages, last step, {seeds}:

| Stage | Data | Training |
|---|---|---|
| 1 | 4,980 Cochrane reviews: {"title + criteria" if a.title else "criteria"}, included studies (label 1), PubMed similar articles (label 0); 166,609 rows | 1 epoch, lr 1e-4, 3% warmup, cosine to 0 |
| 2 | CLEF TAR 2019 DTA development topics (71 reviews), abstract-level includes + 1 exclude each; 14,238 rows | same adapter continued, 1 epoch, lr 1e-4, 10% warmup, cosine to 0 |

Loss: cross-entropy + Brier over the two answers (OneJev). No label of any evaluation review is used.

## Validation (17 CLEF TAR 2019 Intervention val reviews, macro mean, in %)

| Labels | MAP | WSS@95% | TNR@95% |
|---|---|---|---|
| abstract level | {m['abstract', 'MAP']:.1f} | {m['abstract', 'WSS@95%']:.1f} | {m['abstract', 'TNR@95%']:.1f} |
| content level | {m['final', 'MAP']:.1f} | {m['final', 'WSS@95%']:.1f} | {m['final', 'TNR@95%']:.1f} |

Scored with the adapter unmerged in PyTorch, fp32 readout. Test results: see the paper.

## Use

```python
from peft import PeftModel
from transformers import AutoModelForCausalLM

base = AutoModelForCausalLM.from_pretrained("{base_id}", revision="{base_rev}", dtype="bfloat16")
model = PeftModel.from_pretrained(base, "{repo}")
```

Inputs must use OneJev's slot prompt ([OneJev](https://github.com/OmniJev/OneJev) @ `9bacd38`, `train.common`):
state `{state}`; question of type `noul` whose instructions are
"The record should be included in the systematic review: it meets all inclusion criteria and none of the exclusion
criteria." followed by `\\n\\nRecord:\\n` and the record as indented JSON (`title`, `abstract`; title only if there is
no abstract). P(include) is the softmax over the logits of option letters A (yes) and B (no) at the last token.
Serve in this order (review as state, record in the question); the paper's code handles rendering and vLLM serving.

Files: `args.json` (training arguments), `val_metrics.jsonl` (val at the last step), `stage1_adapter.txt`.
"""
(out / "README.md").write_text(card)
print(f"{repo}: {sum(f.stat().st_size for f in out.iterdir()) / 1e6:.0f} MB in {out}")
if a.dry_run:
    sys.exit(0)

from huggingface_hub import HfApi  # noqa: E402
api = HfApi()
api.create_repo(repo, private=True, exist_ok=True, repo_type="model")
assert api.model_info(repo).private, f"{repo} is not private"
api.upload_folder(repo_id=repo, folder_path=str(out),
                  commit_message=f"{a.run}: continued-adapter recipe, last step" + (", review title + criteria" if a.title else ""))
print("uploaded", repo)
