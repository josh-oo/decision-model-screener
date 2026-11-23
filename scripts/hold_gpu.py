"""Hold GPU memory so no other job can start on the GPU: allocate (and touch) N GB, then sleep until killed.

  CUDA_VISIBLE_DEVICES=0 .venv/bin/python scripts/hold_gpu.py --gb 70
"""
import argparse, time
import torch
ap = argparse.ArgumentParser(); ap.add_argument("--gb", type=float, required=True); a = ap.parse_args()
x = torch.ones(int(a.gb * 2**30), dtype=torch.uint8, device="cuda:0")
print(f"holding {a.gb:g} GB on {torch.cuda.get_device_name(0)}", flush=True)
while True:
    time.sleep(3600)
