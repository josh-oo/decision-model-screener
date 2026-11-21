"""Merge a OneJev LoRA adapter into its base model for vLLM.

  python scripts/export_onejev_merged.py --run <run dir name> [--adapter adapter] [--model <base dir>]

Loads the base text model as OneJev trains it (Qwen3_5ForCausalLM), applies runs/<run>/<adapter>, merges, and writes
runs/<run>/merged/<adapter>/ (bf16 safetensors + tokenizer + chat template). vLLM serves it as a plain generative
Qwen3.5; the screening score is the A/B readout of the slot prompt (scripts/slot_format.py).
"""
import argparse, shutil, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "external" / "OneJev"))
ap = argparse.ArgumentParser()
ap.add_argument("--run", required=True); ap.add_argument("--adapter", default="adapter")
ap.add_argument("--model", default=str(Path.home() / ".cache/huggingface/hub/models--OmniJev--OneJev-0.8B/snapshots/"
                                       "c02e305b430b56c1e82f9675ba8c293a22646891"))
args = ap.parse_args()
import torch  # noqa: E402
from peft import PeftModel  # noqa: E402
from train import common  # noqa: E402

R = ROOT / "runs" / args.run
out = R / "merged" / args.adapter
b = common.load_bundle(args.model, device="cpu", dtype="bfloat16")
m = PeftModel.from_pretrained(b.model, str(R / args.adapter)).merge_and_unload()
m.save_pretrained(str(out), safe_serialization=True)
b.tokenizer.save_pretrained(str(out))
if (Path(args.model) / "chat_template.jinja").exists():
    shutil.copy(Path(args.model) / "chat_template.jinja", out / "chat_template.jinja")
print("wrote", out, m.config.architectures)
