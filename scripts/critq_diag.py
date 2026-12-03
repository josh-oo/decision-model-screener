"""Per-question diagnostics for criterion questions, on the 9 error-analysis val reviews only (even positions of the
sorted review list; the other 8 are never inspected). Abstract-level labels.

  .venv/bin/python scripts/critq_diag.py QUESTIONS.json [--run base_9B_seed0]

Per question: median p for includes and excludes, AUC of the question alone (exclude questions: 1 - p), and
"blame" = share of includes for which this question is the bottleneck of rule A (lowest include p, or an exclude p
above that). Also the lowest-ranked includes under rule A with their per-question answers.
"""
import argparse, json, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
import pandas as pd  # noqa: E402


def roc_auc_score(y, s):
    r = pd.Series(s).rank().values
    n1 = int(y.sum()); n0 = len(y) - n1
    return (r[y.values == 1].sum() - n1 * (n1 + 1) / 2) / (n1 * n0)

ap = argparse.ArgumentParser()
ap.add_argument("questions")
ap.add_argument("--run", default="base_9B_seed0")
ap.add_argument("--worst", type=int, default=3)
args = ap.parse_args()

Q = {k: v for k, v in json.loads(Path(args.questions).read_text()).items() if not k.startswith("_")}
DIAG = sorted(Q)[0::2]
ans = pd.read_json(ROOT / "runs/critq" / args.run / "answers.jsonl", lines=True).drop_duplicates(
    ["record_id", "question"], keep="last").set_index(["record_id", "question"]).p_yes
base = pd.read_json(ROOT / "runs/final" / args.run / "vllm/val_scores.jsonl", lines=True)
pd.set_option("display.width", 250, "display.max_colwidth", 90)

for rid in DIAG:
    b = base[base.review_id == rid].set_index("record_id")
    y = b.label_abstract.astype(int)
    P = pd.DataFrame({q: ans.reindex(list(zip(b.index, [q] * len(b)))).values for _, _, q in Q[rid]}, index=b.index)
    inc = [q for t, _, q in Q[rid] if t == "include"]
    exc = [q for t, _, q in Q[rid] if t == "exclude"]
    good = pd.concat([P[inc], 1 - P[exc]], axis=1)  # "criterion satisfied" view
    A = P[inc].prod(axis=1) - (P[exc].max(axis=1) if exc else 0)
    blame = good[y == 1].idxmin(1).value_counts(normalize=True)
    rows = []
    for t, s, q in Q[rid]:
        rows.append({"type": t[:3], "sec": s[:5], "med_inc": P.loc[y == 1, q].median(), "med_exc": P.loc[y == 0, q].median(),
                     "auc": roc_auc_score(y, good[q]) if 0 < y.sum() < len(y) else float("nan"),
                     "blame": blame.get(q, 0.0), "q": q})
    print(f"\n### {rid}: {len(b)} records, {y.sum()} includes (abs)")
    print(pd.DataFrame(rows).round(2).to_string(index=False))
    rank = A.rank(ascending=False, method="first")
    worst = rank[y == 1].sort_values(ascending=False).head(args.worst).index
    for r in worst:
        print(f"  low include {r} rank {int(rank[r])}/{len(b)}  A={A[r]:.3f}  " +
              "  ".join(f"{s[:3]}:{P.loc[r, q]:.2f}" for t, s, q in Q[rid]))
