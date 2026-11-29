"""Probes on the 0.8B's hidden states that predict the 9B's score (user, 2026-11-28). Val only.

Target: the 9B's logit (log P(yes) - log P(no), vLLM scores). No labels are used to fit, so at PubMed scale the probe can
be fitted on any records the 9B has scored. Probe = ridge regression on one tapped layer (+ the 0.8B logit), fitted
leave-one-review-out over the 17 val reviews; the ridge alpha is chosen by an inner leave-one-review-out on the other 16
(MSE). Features are standardised with the mean/std of all val records (no labels, no target).

Reported, per held-out review, pooled over reviews:
1. fidelity: Pearson r with the 9B logit, and the AUC for "the 9B keeps a record the 0.8B drops" at corrected P cutoffs;
2. the probe as a ranker on its own (cost of the 0.8B): MAP and TNR@95% at both label levels;
3. the probe as a router: send the top f of each review's records (by router score) to the 9B; final order = routed
   records by 9B score, then the rest by router score; recall of abstract-level includes routed, MAP / TNR@95%.

  .venv/bin/python scripts/probe_eval.py [RUN]   -> results/probe/<RUN>/report_val.md
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "release"))
from screener.metrics import per_review  # noqa: E402

RUN = sys.argv[1] if len(sys.argv) > 1 else "0.8B_cochrane_lr0.0001_dta_seed1"
BIG = {"4B": "4B_cochrane_lr0.0001_dta_seed1", "9B": "9B_cochrane_lr0.0001_dta_seed1"}
ALPHAS = (1e2, 1e3, 1e4, 1e5, 1e6)       # v2: wider, so the choice is not at the edge
WEIGHT_NEAR = 10.0
CUTS = (0.003, 0.01, 0.03)                       # corrected P cutoffs (as in pyramid.py)
FRACS = (0.05, 0.1, 0.15, 0.2, 0.3)
SHIFT = np.log(0.0175 / 0.9825)                  # prior correction: training share 0.5 -> 1.75%
D = ROOT / "results/probe" / RUN


def logit(p):
    p = np.clip(p, 1e-12, 1 - 1e-12)
    return np.log(p / (1 - p))


z = np.load(D / "val.npz", allow_pickle=True)
df = pd.DataFrame({"review_id": z["review_id"], "record_id": z["record_id"], "x08": z["logit"]})
v = pd.read_json(ROOT / "runs/final" / RUN / "vllm/val_scores.jsonl", lines=True)
df = df.merge(v.assign(z08=logit(v.p))[["review_id", "record_id", "z08", "label_abstract", "label_final"]],
              on=["review_id", "record_id"], validate="1:1")
for k, r in BIG.items():
    b = pd.read_json(ROOT / "runs/final" / r / "vllm/val_scores.jsonl", lines=True)
    df = df.merge(b.assign(**{f"z{k}": logit(b.p)})[["review_id", "record_id", f"z{k}"]], on=["review_id", "record_id"],
                  validate="1:1")
assert len(df) == len(z["logit"])
lines = [f"# Probes v2 (0.8B logit unpenalised, wider alpha grid, optional weighting): 0.8B hidden states -> 9B logit ({RUN}, val, LORO)", "",
         f"{len(df):,} records, {df.review_id.nunique()} reviews. Check: r(extracted 0.8B logit, vLLM 0.8B logit) = "
         f"{np.corrcoef(df.x08, df.z08)[0, 1]:.4f}", ""]

rev = df.review_id.values
reviews = sorted(set(rev))
y = df.z9B.values


def std(X):
    return (X - X.mean(0)) / (X.std(0) + 1e-6)


def loro_ridge(H, weight=None):
    """Held-out predictions of the 9B logit from [1, 0.8B logit, hidden state H]; the intercept and the 0.8B logit are
    not penalised (the hidden state only explains the gap to the 9B), H is ridge-penalised with alpha chosen by inner
    LORO (weighted MSE). weight: per-record weights for fit and inner error (None = 1). Per-review weighted X'X / X'y
    sums make every fold cheap. Runs on the GPU (float64)."""
    import torch
    dev = torch.device("cuda:0")
    X = np.hstack([np.ones((len(H), 1)), std(df[["z08"]].values), std(H.astype(np.float64))])
    Xt = torch.tensor(X, device=dev)
    yt = torch.tensor(y, device=dev)
    wt = torch.tensor(np.ones(len(y)) if weight is None else weight, device=dev, dtype=torch.float64)
    idx = {r: torch.tensor(np.flatnonzero(rev == r), device=dev) for r in reviews}
    G = {r: ((Xt[idx[r]] * wt[idx[r], None]).T @ Xt[idx[r]], (Xt[idx[r]] * wt[idx[r], None]).T @ yt[idx[r]])
         for r in reviews}
    P = torch.ones(X.shape[1], device=dev, dtype=torch.float64); P[:2] = 0

    def fit(train):
        A = sum(G[r][0] for r in train); bb = sum(G[r][1] for r in train)
        return {a: torch.linalg.solve(A + torch.diag(a * P), bb) for a in ALPHAS}

    def werr(q, b):
        e = (Xt[idx[q]] @ b - yt[idx[q]]) ** 2
        return float((e * wt[idx[q]]).sum() / wt[idx[q]].sum())

    pred, chosen = np.zeros(len(y)), []
    for r in reviews:
        tr = [q for q in reviews if q != r]
        err = {a: 0.0 for a in ALPHAS}
        for q in tr:
            for a, b in fit([s for s in tr if s != q]).items():
                err[a] += werr(q, b)
        a = min(err, key=err.get); chosen.append(a)
        pred[rev == r] = (Xt[idx[r]] @ fit(tr)[a]).cpu().numpy()
    return pred, chosen


def auc(yb, s):
    yb = np.asarray(yb, bool); r = pd.Series(s).rank().values; n1 = yb.sum(); n0 = len(yb) - n1
    return (r[yb].sum() - n1 * (n1 + 1) / 2) / (n1 * n0)


scores = {"0.8B logit": df.z08.values, "4B logit (pays the 4B)": df.z4B.values}
taps = [k for k in z.files if k.startswith("layer") or k == "final"]
# v2 weighting (no labels): records near or above the routing cutoffs count WEIGHT_NEAR times; near = the 0.8B or the
# 9B raw logit >= the P=0.01 corrected cutoff - 4. One fixed choice, not tuned.
t01 = logit(0.01) - SHIFT
near = (df.z08.values >= t01 - 4) | (y >= t01 - 4)
lines.append(f"- weighted fits: {near.mean():.1%} of records are 'near' (weight {WEIGHT_NEAR}), the rest weight 1")
feats = {t: z[t] for t in taps if t != "layer12"}
feats["all taps"] = np.hstack([z[t] for t in taps])
for t, H in feats.items():
    for wname, w in (("", None), (", weighted", np.where(near, WEIGHT_NEAR, 1.0))):
        p, a = loro_ridge(H, w)
        scores[f"probe {t}{wname}"] = p
        lines.append(f"- probe {t}{wname}: alpha chosen per fold {dict(pd.Series(a).value_counts())}")
lines.append("")

# 1. fidelity
rows = []
for name, s in scores.items():
    rr = {"score": name, "r pooled": np.corrcoef(s, y)[0, 1],
          "r per review (mean)": np.mean([np.corrcoef(s[rev == q], y[rev == q])[0, 1] for q in reviews])}
    for c in CUTS:
        t = logit(c) - SHIFT                                   # raw-scale cutoff
        drop = df.z08.values < t
        rr[f"AUC 9B-keeps-0.8B-drop @{c}"] = auc((y >= t)[drop], s[drop])
    rows.append(rr)
lines += ["## 1. Fidelity to the 9B", "", pd.DataFrame(rows).round(3).to_markdown(index=False), ""]


def metrics(order_score):
    m = per_review(df.assign(p=order_score)[["review_id", "record_id", "p", "label_abstract", "label_final"]])
    return m.groupby(["metric", "level"]).value.mean()


# 2. ranker on its own
rows = []
for name, s in list(scores.items()) + [("9B logit (pays the 9B)", y)]:
    m = metrics(s)
    rows.append({"ranker": name, **{f"{k} {l}": m[(k, l)] for k in ("MAP", "TNR@95%") for l in ("abstract", "final")}})
lines += ["## 2. As a ranker (labels: abstract = CLEF abstract-level, final = content-level)", "",
          pd.DataFrame(rows).round(1).to_markdown(index=False), ""]

# 3. router: top f per review goes to the 9B
rows = []
for name, s in scores.items():
    if "4B" in name:
        continue
    for f in FRACS:
        rank = pd.Series(s).groupby(rev).rank(ascending=False, pct=True).values
        routed = rank <= f
        final = np.where(routed, 1000 + y, s - 1000)          # routed first by 9B, rest by router
        m = metrics(final)
        inc = df.label_abstract.values == 1
        rec = np.mean([routed[(rev == q) & inc].mean() for q in reviews if inc[rev == q].any()])
        rows.append({"router": name, "f to 9B": f, "abs includes routed (macro)": 100 * rec,
                     **{f"{k} {l}": m[(k, l)] for k in ("MAP", "TNR@95%") for l in ("abstract", "final")}})
lines += ["## 3. As a router (top f of each review -> 9B)", "", pd.DataFrame(rows).round(2).to_markdown(index=False)]
(D / "report_val_v2.md").write_text("\n".join(lines) + "\n")
print("\n".join(lines))
