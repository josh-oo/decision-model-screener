"""Screening pyramid with one cost knob instead of a threshold grid (user, 2026-11-28; plan E2).

Rule: a record scored by stage k goes on to stage k+1 if P(include) * V >= c_{k+1}, i.e. P >= c_{k+1} / V, where
- P = the stage's prior-corrected probability (training include share 0.5 -> natural share 1.75% of the 71 DTA training
  topics; entry 36: calibrated across reviews after this correction),
- c_{k+1} = GPU seconds per record of the next model (1 / its mean per-review vLLM speed on val; fixed, so test uses
  exactly the thresholds chosen on val),
- V = the GPU seconds one include is worth: the only parameter. Swept over VS; each V gives one point per chain.
The last model ranks the survivors; dropped records follow below, by the stage that dropped them (later first), each
by its own score (as scripts/pyramid.py). MedCPT is not in the knob chains (its score is no probability).

Chains: 0.8B -> 9B, 4B -> 9B, 0.8B -> 4B -> 9B, 0.8B -> 4B, and the single models.
Final score: "last" = the last model's score (as the grid pyramid); "stack" = logistic regression on the logits of all
models in the chain (fitted on val, leave-one-review-out for val, all 17 val reviews for test; 3-4 weights).
Choice on val: per final-score variant the cheapest (chain, V) with val abstract-level sensitivity >= 95% (a), and the
cheapest that also keeps the val TNR@95% abs within 1 point of the 9B (b); both applied once to test and test_other.
Cost: GPU seconds with the split's own speeds, relative to the 9B on every record. 0.8B: per seed, mean over seeds.

  .venv/bin/python scripts/pyramid_knob.py   -> results/pyramid_knob/{summary.csv,report.md}
"""
import json, sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "release"))
from screener.metrics import ranked_metrics  # noqa: E402

RUNS, PYR = ROOT / "runs/final", ROOT / "results/pyramid"
OUT = ROOT / "results/pyramid_knob"
MODELS = {"0.8B": "0.8B_cochrane_lr0.0001_dta_seed{s}", "4B": "4B_cochrane_lr0.0001_dta_seed1",
          "9B": "9B_cochrane_lr0.0001_dta_seed1"}
SEEDS, SPLITS = (1, 2, 3), ("val", "test", "test_other")
CHAINS = [["0.8B"], ["4B"], ["9B"], ["0.8B", "9B"], ["4B", "9B"], ["0.8B", "4B", "9B"], ["0.8B", "4B"]]
VS = np.round(np.logspace(-1, 4, 51), 4)     # 0.1 ... 10,000 GPU seconds per include
PI_TRUE, PI_TRAIN = 0.0175, 0.5
SHIFT = np.log(PI_TRUE / (1 - PI_TRUE)) - np.log(PI_TRAIN / (1 - PI_TRAIN))
METRICS = ("MAP", "WSS@95%", "TNR@95%", "R@10%")
COST = {k: 1 / v for k, v in json.loads((PYR / "speed_val.json").read_text()).items()}   # thresholds: val speeds


def logit(p):
    p = np.clip(p, 1e-12, 1 - 1e-12)
    return np.log(p / (1 - p))


def table(split, seed):
    out = None
    for size, run in MODELS.items():
        d = pd.read_json(RUNS / run.format(s=seed) / "vllm" / f"{split}_scores.jsonl", lines=True)
        d = d[["review_id", "record_id", "p", "label_abstract", "label_final"]].rename(columns={"p": size})
        out = d if out is None else out.merge(d[["review_id", "record_id", size]], on=["review_id", "record_id"], validate="1:1")
    for size in MODELS:
        out[f"z {size}"] = logit(out[size].values) + SHIFT          # corrected logit
        out[f"pc {size}"] = 1 / (1 + np.exp(-out[f"z {size}"].values))
    return out


def fit_stack(df, chain):
    """Logistic regression (IRLS, small ridge) of the abstract-level label on the chain's corrected logits."""
    X = np.column_stack([np.ones(len(df))] + [df[f"z {m}"].values for m in chain])
    y = df.label_abstract.values.astype(float)
    w = np.zeros(X.shape[1])
    for _ in range(50):
        p = 1 / (1 + np.exp(-X @ w))
        g = X.T @ (y - p) - 1e-3 * w
        H = (X * (p * (1 - p))[:, None]).T @ X + 1e-3 * np.eye(len(w))
        step = np.linalg.solve(H, g)
        w += step
        if np.abs(step).max() < 1e-8:
            break
    return w


def screen(g, chain, V, final, w):
    """Ranked labels of one review, records scored per model, survivors."""
    n = len(g)
    alive, stage_of, scored = np.ones(n, bool), np.full(n, len(chain) - 1), {}
    for k, m in enumerate(chain):
        scored[m] = int(alive.sum())
        if k < len(chain) - 1:
            drop = alive & (g[f"pc {m}"].values < COST[chain[k + 1]] / V)
            stage_of[drop] = k
            alive &= ~drop
    if final == "stack":
        last = np.column_stack([np.ones(n)] + [g[f"z {m}"].values for m in chain]) @ w
    else:
        last = g[f"z {chain[-1]}"].values
    key = np.where(stage_of == len(chain) - 1, last, 0.0)
    for k, m in enumerate(chain[:-1]):
        key = np.where(stage_of == k, g[f"z {m}"].values, key)
    order = np.lexsort((g.record_id.values, -key, -stage_of))
    return g.iloc[order], scored, alive


def evaluate(df, chain, V, final, fit_df, loro):
    rows = []
    w_all = fit_stack(fit_df, chain) if final == "stack" and not loro else None
    for rid, g in df.groupby("review_id"):
        w = (fit_stack(df[df.review_id != rid], chain) if loro else w_all) if final == "stack" else None
        ranked, scored, alive = screen(g, chain, V, final, w)
        r = {"review_id": rid, "records": len(g), **{f"scored {k}": v for k, v in scored.items()}}
        for lvl, col in (("abstract", "label_abstract"), ("content", "label_final")):
            y = g[col].values
            if y.sum():
                r[f"sensitivity {lvl}"] = 100 * y[alive].sum() / y.sum()
                m = ranked_metrics(ranked[col].values)
                r.update({f"{k} {lvl}": v * 100 for k, v in m.items() if k in METRICS})
        rows.append(r)
    return pd.DataFrame(rows)


OUT.mkdir(parents=True, exist_ok=True)
tabs = {sp: {s: table(sp, s) for s in SEEDS} for sp in SPLITS}
summary = []
for split in SPLITS:
    rate = json.loads((PYR / f"speed_{split}.json").read_text())
    for final in ("last", "stack"):
        for chain in CHAINS:
            if final == "stack" and len(chain) == 1:
                continue
            for V in (VS if len(chain) > 1 else [np.inf]):
                r = pd.concat([evaluate(tabs[split][s], chain, V, final, tabs["val"][s], loro=split == "val")
                               for s in SEEDS])
                m = r.groupby("review_id").mean()
                cost = sum(m[f"scored {k}"].sum() / rate[k] for k in chain)
                row = {"split": split, "final": final, "chain": " -> ".join(chain), "V": V,
                       "cost vs 9B on all": round(cost / (m.records.sum() / rate["9B"]), 3)}
                row.update({f"share scored {k}": round(m[f"scored {k}"].sum() / m.records.sum(), 3) for k in chain})
                row.update({c: round(m[c].mean(), 1) for c in m.columns if c.startswith(("sensitivity", *METRICS))})
                summary.append(row)
summ = pd.DataFrame(summary)
summ.to_csv(OUT / "summary.csv", index=False)

val = summ[summ.split == "val"]
ref = val[(val.chain == "9B") & (val.final == "last")]["TNR@95% abstract"].iloc[0]
cols = ["final", "chain", "V", "cost vs 9B on all", "sensitivity abstract", "sensitivity content", "MAP abstract",
        "TNR@95% abstract", "MAP content", "TNR@95% content"]
picks = {}
for final in ("last", "stack"):
    v = val[(val.final == final) & (val.chain.str.contains("->"))]
    a = v[v["sensitivity abstract"] >= 95].sort_values("cost vs 9B on all")
    b = a[a["TNR@95% abstract"] >= ref - 1]
    picks[f"{final} (a)"] = a.iloc[0][["chain", "V"]].tolist() if len(a) else None
    picks[f"{final} (b)"] = b.iloc[0][["chain", "V"]].tolist() if len(b) else None
with open(OUT / "report.md", "w") as f:
    f.write("# Pyramid with one cost knob V (GPU seconds per include)\n\nThresholds P_corrected >= c_next / V; costs per "
            "record from val speeds: " + ", ".join(f"{k} {1000 * v:.1f} ms" for k, v in COST.items()) + ".\n\n"
            "Chosen on val: (a) cheapest with >= 95% of the abstract-level includes kept; (b) also TNR@95% abs within "
            f"1 point of the 9B ({ref}).\n\n")
    for k, p in picks.items():
        f.write(f"- {k}: {p}\n")
    for split in SPLITS:
        s = summ[summ.split == split]
        sel = s[s.chain.isin(["0.8B", "4B", "9B"])]
        for k, p in picks.items():
            if p:
                sel = pd.concat([sel, s[(s.final == k.split()[0]) & (s.chain == p[0]) & (s.V == p[1])]])
        f.write(f"\n## {split}\n\n" + sel[cols].to_markdown(index=False) + "\n")
        for final in ("last", "stack"):
            fr = s[(s.final == final) & s.chain.str.contains("->")].sort_values("cost vs 9B on all")
            fr = fr[fr["TNR@95% abstract"] > fr["TNR@95% abstract"].cummax().shift(fill_value=-1)]
            f.write(f"\nFrontier ({final}; cost vs TNR@95% abs, descriptive):\n\n" + fr[cols].to_markdown(index=False) + "\n")
print(open(OUT / "report.md").read())
