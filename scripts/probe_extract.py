"""Hidden states of the 0.8B at the readout token, for probes that predict a larger model's score (user, 2026-11-28).

Loads the merged 0.8B run (what vLLM serves), renders every record as OneJev does (production rendering, no
augmentation) and stores, per record, the hidden state at the last prompt token from three layers (middle, 3/4, and
the final norm = the input of the readout) plus the model's own P(include) as a check against the vLLM scores.

  SCREENER_DATA=data/release SCREENER_RUNS=runs/final ONEJEV=external/OneJev CUDA_VISIBLE_DEVICES=0 \
    .venv/bin/python scripts/probe_extract.py RUN SPLIT   -> results/probe/<RUN>/<SPLIT>.npz
"""
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd
import torch

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "release"))
from screener import DATA, RUNS, data, model  # noqa: E402
from train import common  # noqa: E402

run, split = sys.argv[1], sys.argv[2]
out = ROOT / "results/probe" / run / f"{split}.npz"
assert not out.exists(), f"{out} exists"
out.parent.mkdir(parents=True, exist_ok=True)

rows = data.read(DATA / "rows" / "benchmark" / f"{split}.jsonl")
meta = pd.DataFrame(data.read(DATA / "rows" / "benchmark" / f"{split}.meta.jsonl"))
bundle = model.load(RUNS / run / "merged" / "adapter")
net = bundle.model

layers = max((m for n, m in net.named_modules() if isinstance(m, torch.nn.ModuleList) and n.endswith("layers")),
             key=len)
L = len(layers)
taps = {f"layer{L // 2}": layers[L // 2], f"layer{3 * L // 4}": layers[3 * L // 4],
        "final": net.get_output_embeddings()}   # input of the readout = final normed hidden state
grab, cur = {}, {}


def hook(name, pre):
    def f(mod, inp, outp=None):
        x = inp[0] if pre else (outp[0] if isinstance(outp, tuple) else outp)
        cur[name] = x
    return f


for name, m in taps.items():
    if name == "final":
        m.register_forward_pre_hook(hook(name, True))
    else:
        m.register_forward_hook(hook(name, False))

# lm_head only sees the kept positions (logits_to_keep); ask for every position so all taps index the same way
common._TENSOR_KEEP = False
texts = [common.render_example(r, bundle.render_prompt, i, seed=None, augment=False).prompt for i, r in enumerate(rows)]
ids = [bundle.encode(t) for t in texts]
batches = common.length_bucket_batches([len(x) for x in ids], 32768, 64, shuffle_seed=None)
feats = {n: np.zeros((len(rows), net.config.get_text_config().hidden_size), np.float16) for n in taps}
logit = np.zeros(len(rows))
dev = torch.device("cuda:0")
t0 = time.time()
with torch.inference_mode(), torch.autocast("cuda", dtype=torch.bfloat16), model.fp32_readout(net):
    for bi, b in enumerate(batches):
        input_ids, mask, ends = common.pad_batch([ids[i] for i in b], bundle.tokenizer.pad_token_id, dev)
        cur.clear()
        vocab = common.readout_logits(net, input_ids, mask, ends)
        sel, _ = common.slot_view(vocab, bundle.slot_ids, [2] * len(b))
        sel = sel.float()
        r = torch.arange(len(b), device=dev)
        e = torch.tensor(ends, device=dev)
        for n in taps:
            x = cur[n]
            pos = e - (input_ids.shape[1] - x.shape[1])     # the readout may see only a tail of the positions
            feats[n][b] = x[r, pos].float().cpu().numpy().astype(np.float16)
        logit[b] = (sel[:, 0] - sel[:, 1]).cpu().numpy()   # log P(yes) - log P(no)
        if bi % 100 == 0:
            print(f"batch {bi}/{len(batches)}  {time.time() - t0:.0f} s", flush=True)
print(f"{len(rows):,} records in {time.time() - t0:.0f} s")
np.savez(out, review_id=meta.review_id.values, record_id=meta.record_id.values, logit=logit, **feats)
