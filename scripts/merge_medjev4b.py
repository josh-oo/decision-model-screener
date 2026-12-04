"""Text-only checkpoints for the zero-shot MedJev-4B check (user, 2026-12-01), on CPU in fp32, saved bf16:

  .venv/bin/python scripts/merge_medjev4b.py

- data/models/medjev-4b-merged: Qwen/Qwen3.5-4B @ 851bf6e8 (data/models/Qwen3.5-4B, the revision the adapter's own
  medjev.py pins) + helloimsaif/medjev-4b-lora @ 06383f4a merged (peft merge_and_unload).
- data/models/Qwen3.5-4B-text: the same base without the adapter (control: same loading and saving path).
Both are Qwen3_5ForCausalLM (text only), like our merged decision models, so vLLM serves them the same way.
"""
import shutil
from pathlib import Path

import torch
from peft import PeftModel
from transformers import AutoTokenizer, Qwen3_5ForCausalLM

ROOT = Path(__file__).resolve().parent.parent
BASE, ADAPTER = ROOT / "data/models/Qwen3.5-4B", ROOT / "data/models/medjev/helloimsaif__medjev-4b-lora"
tok = AutoTokenizer.from_pretrained(BASE)
for name, adapter in (("Qwen3.5-4B-text", None), ("medjev-4b-merged", ADAPTER)):
    out = ROOT / "data/models" / name
    if (out / "config.json").exists():
        continue
    m = Qwen3_5ForCausalLM.from_pretrained(BASE, dtype=torch.float32)
    if adapter:
        m = PeftModel.from_pretrained(m, str(adapter))
        n = sum("lora_A" in k for k, _ in m.named_parameters())
        assert n == 176, n   # 352 adapter tensors = 176 A/B pairs, all matched
        m = m.merge_and_unload()
    m.to(torch.bfloat16).save_pretrained(out)
    tok.save_pretrained(out)
    if (BASE / "chat_template.jinja").exists():
        shutil.copy(BASE / "chat_template.jinja", out / "chat_template.jinja")
    print("saved", out, flush=True)
