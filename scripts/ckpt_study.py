"""0.8B checkpoint study (user, 2026-11-27): choose the stage-1 checkpoint on val, or take the last one because stage 2
recovers it? Reads runs/final/ckpt-study (3 seeds; stage 1 saved and scored every 441 steps; stage 2 from every saved
checkpoint and from the last step). Val only.

Policies, per seed: last = stage 2 from the last stage-1 step (the recipe); best-s1 = stage 2 from the stage-1
checkpoint with the best stage-1 val MAP abs (ties -> later step; the last step is a candidate); oracle = the best
stage-2 result by val MAP abs (upper bound of any selection, itself chosen on val).
Prints stage-1 and stage-2 val per checkpoint, Spearman of stage-1 vs stage-2 MAP abs over checkpoints per seed, and
each policy's mean over seeds with a paired 95% bootstrap CI over reviews against "last".

  python scripts/ckpt_study.py [RUNS_DIR]
"""
import json, sys
from pathlib import Path

import numpy as np
import pandas as pd


ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "release"))
from screener.metrics import per_review  # noqa: E402

RUNS = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "runs/final/ckpt-study"
SEEDS = (1, 2, 3)


def last_scores(run: Path) -> Path:
    return sorted((run / "val_scores").glob("step-*.jsonl"))[-1]


def reviews(f: Path) -> pd.Series:
    df = per_review(pd.read_json(f, lines=True))
    return df.set_index(["level", "metric", "review_id"]).value


rows, chosen = [], {p: [] for p in ("last", "best-s1", "oracle")}
for s in SEEDS:
    s1 = RUNS / f"0.8B_cochrane_lr0.0001_seed{s}"
    last = json.loads((s1 / "log.jsonl").read_text().splitlines()[-1])["steps"]
    steps = sorted(int(p.name.split("step")[1]) for p in s1.glob("adapter-step*")) + [last]
    per = {}
    for st in steps:
        s1r = reviews(s1 / "val_scores" / f"step-{st:06d}.jsonl")
        name = f"0.8B_cochrane_lr0.0001_dta_seed{s}" if st == last else f"0.8B_cochrane_lr0.0001_step{st}_dta_seed{s}"
        if not (RUNS / name / "adapter").exists():
            print(f"missing: {name}"); continue
        s2r = reviews(last_scores(RUNS / name))
        per[st] = s2r
        m = lambda r, lvl, k: r[lvl, k].mean()
        rows.append({"seed": s, "step": st, "s1 MAP abs": m(s1r, "abstract", "MAP"), "s1 MAP content": m(s1r, "final", "MAP"),
                     "s2 MAP abs": m(s2r, "abstract", "MAP"), "s2 WSS abs": m(s2r, "abstract", "WSS@95%"),
                     "s2 MAP content": m(s2r, "final", "MAP"), "s2 WSS content": m(s2r, "final", "WSS@95%")})
    t = pd.DataFrame([r for r in rows if r["seed"] == s]).set_index("step")
    if last not in per or len(t) < 2:
        continue
    b1 = max(t.index, key=lambda st: (round(t.loc[st, "s1 MAP abs"], 6), st))
    orc = max(t.index, key=lambda st: (round(t.loc[st, "s2 MAP abs"], 6), st == last))
    for p, st in (("last", last), ("best-s1", b1), ("oracle", orc)):
        chosen[p].append((s, st, per[st]))
    rho = t["s1 MAP abs"].rank().corr(t["s2 MAP abs"].rank())
    print(f"seed {s}: best stage-1 step {b1}, oracle step {orc}, last {last}; Spearman(s1, s2 MAP abs) = {rho:+.2f}")

pd.set_option("display.width", 200)
print("\nval per checkpoint (stage 1 = before stage 2; s2 = after stage 2 from that checkpoint):")
print(pd.DataFrame(rows).round(1).to_string(index=False))

rng = np.random.default_rng(0)
mean = {p: pd.concat([r for _, _, r in v], axis=1).mean(axis=1) for p, v in chosen.items() if v}
print(f"\npolicies, mean over seeds per review, then over reviews; steps chosen: "
      + "; ".join(f"{p} {[st for _, st, _ in v]}" for p, v in chosen.items()))
for lvl, k in (("abstract", "MAP"), ("abstract", "WSS@95%"), ("abstract", "TNR@95%"), ("final", "MAP"),
               ("final", "WSS@95%"), ("final", "TNR@95%")):
    line = f"{lvl:8s} {k:8s} last {mean['last'][lvl, k].mean():5.1f}"
    for p in ("best-s1", "oracle"):
        d = (mean[p][lvl, k] - mean["last"][lvl, k]).values
        lo, hi = np.percentile(rng.choice(d, (10000, len(d))).mean(1), [2.5, 97.5])
        line += f" | {p} {mean[p][lvl, k].mean():5.1f} ({d.mean():+4.1f} [{lo:+4.1f}, {hi:+4.1f}])"
    print(line)
