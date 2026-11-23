"""OneJev training (train.sft, unchanged) with the val scoring of scripts/score_onejev.py inside the training process.

  python scripts/train_onejev.py --data <onejev data dir name> [--val-every N] -- <train.sft arguments>

Replaces train.sft.run_evals, which OneJev calls before the first step (step 0 = base model), every --val-every
steps and after the last step, with score_onejev.score_val on the full val set. The model is the LoRA-wrapped
training model (adapter not merged), in eval mode, with no gradients; scoring uses no random state, so training is
the same as without it. Output files are those of scripts/score_onejev.py. Run from the repository root; the run
directory is <--runs-dir>/<--name> as given to train.sft.
"""
import argparse, builtins, json, os, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import score_onejev  # noqa: E402  (also puts src/ and external/OneJev on sys.path)
import tracking  # noqa: E402
from train import sft  # noqa: E402  (OneJev)

ap = argparse.ArgumentParser()
ap.add_argument("--data", required=True, help="directory name under data/processed/onejev/")
ap.add_argument("--val-every", type=int, required=True, help="score val every this many steps (plus step 0 and the end)")
ap.add_argument("--val-batch-tokens", type=int, default=32768)
ap.add_argument("--val-limit", type=int, default=0, help="smoke tests only: score the first N val rows")
ap.add_argument("--no-track", action="store_true", help="do not log to the Trackio server")
ap.add_argument("--no-eval-at-start", action="store_true",
                help="skip the step-0 val scoring (when the start model's scores already exist)")
ap.add_argument("--reserve-gb", type=float, default=0,
                help="allocate this many GB on the training GPU at the start (default 0)")
args, sft_argv = ap.parse_known_args()
if sft_argv and sft_argv[0] == "--":
    sft_argv = sft_argv[1:]
sft_args = sft.parse_args(sft_argv)
if args.reserve_gb:
    import torch
    _reserve = torch.ones(int(args.reserve_gb * 2**30), dtype=torch.uint8, device=sft_args.device)  # written, so mapped
    print(f"reserved {args.reserve_gb:g} GB placeholder on {sft_args.device}", flush=True)
run = Path(sft_args.runs_dir).resolve()
assert run == (ROOT / "runs").resolve(), "--runs-dir must be runs/ (score_onejev writes there)"

rows, meta, labels = score_onejev.load_val(args.data)
if args.val_limit:
    rows, meta = rows[:args.val_limit], meta[:args.val_limit]
print(f"val: {len(rows)} rows from {args.data}", flush=True)
tracking.init(sft_args.name, {**vars(args), **vars(sft_args)}, enabled=not args.no_track)


class TrackedLog:
    """train.sft's log.jsonl, with each training record also sent to Trackio (train.sft is not edited)."""
    def __init__(self, f):
        self.f = f

    def write(self, s):
        for line in s.splitlines():
            rec = json.loads(line)
            if "event" not in rec:
                tracking.log({f"train/{k}": v for k, v in rec.items() if k != "step"}, step=rec["step"])
        return self.f.write(s)

    def __getattr__(self, k):
        return getattr(self.f, k)


def sft_open(path, mode="r", *a, **kw):
    f = builtins.open(path, mode, *a, **kw)
    return TrackedLog(f) if Path(path).name == "log.jsonl" and "a" in mode else f


sft.open = sft_open   # module global, shadows the builtin inside train.sft only


def run_evals(model, bundle, eval_sets, a, rank, world, step, logf, is_main):
    assert world == 1
    was_training = model.training
    model.eval()
    out = score_onejev.score_val(bundle, rows, meta, labels, a.name, args.data, step, args.val_batch_tokens, a.device,
                                 {"model": a.model, "adapter": f"in-training step {step}"})
    tracking.log({f"val/{k}": v for k, v in out.items()}, step=step)
    import torch
    torch.cuda.empty_cache()
    if was_training:
        model.train()


sft.run_evals = run_evals
# train.sft only calls run_evals when it has an eval set; a placeholder path is never read by the replacement above,
# but load_eval_rows is, so point it at an empty list.
sft.load_eval_rows = lambda path, limit=0: []
code = sft.main(sft_argv + ["--eval", "val=unused", "--eval-every", str(args.val_every)]
                 + ([] if args.no_eval_at_start else ["--eval-at-start"]))
tracking.finish()
sys.exit(code)
