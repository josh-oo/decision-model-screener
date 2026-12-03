"""How often would a criterion question of review A be answered "yes" for an included article of another review B?
(estimates the label noise of cross-review "no" labels; user, 2026-12-02)

  .venv/bin/python scripts/critq_cross_review.py --port 8766 [--pairs 1000]

Data: data/release/rows/cochrane_critq (Stage 1 questions, cleaned GEPA prompt). Sample (seed 0): --pairs reviews A,
each with one random other review B (B != A, B shares no included article with A) and one random included article of B
(cross) and one random included article of A (own, = the true-yes reference). Every question of A is asked for both.
Judge: the scoring server (scripts/critq_score_server.py), here the untrained 9B. Reported per section and type:
share with P(yes) >= 0.5 and the median P(yes), cross vs own. Writes results/critq/cross_review.csv.
"""
import argparse, json, random
from collections import defaultdict
from pathlib import Path

import pandas as pd
import requests

ROOT = Path(__file__).resolve().parent.parent
D = ROOT / "data/release/rows/cochrane_critq"

ap = argparse.ArgumentParser()
ap.add_argument("--port", type=int, default=8766)
ap.add_argument("--pairs", type=int, default=1000)
ap.add_argument("--seed", type=int, default=0)
args = ap.parse_args()

Q = json.loads((D / "questions.json").read_text())
recs, inc = {}, defaultdict(list)
for l, m in zip(open(D / "train.jsonl"), open(D / "train.meta.jsonl")):
    m = json.loads(m)
    if m["q"] == 0:
        recs[m["record_id"]] = json.loads(l)["state"]["record"]
        inc[m["review_id"]].append(m["record_id"])
rng = random.Random(args.seed)
revs = sorted(Q)
rows = []
for a in rng.sample(revs, args.pairs):
    own = set(inc[a])
    while True:
        b = rng.choice(revs)
        if b != a and not own & set(inc[b]):
            break
    r_cross, r_own = rng.choice(inc[b]), rng.choice(inc[a])
    for j, (t, s, q) in enumerate(Q[a]):
        for kind, rid, src in (("cross", r_cross, b), ("own", r_own, a)):
            rows.append({"review_a": a, "review_b": src, "kind": kind, "record_id": rid, "type": t, "section": s,
                         "question": q})
pairs = [{"record": recs[r["record_id"]], "question": r["question"]} for r in rows]
p = []
for i in range(0, len(pairs), 2000):
    resp = requests.post(f"http://127.0.0.1:{args.port}/score", json={"pairs": pairs[i:i + 2000]}, timeout=3600)
    resp.raise_for_status()
    p += resp.json()["p_yes"]
df = pd.DataFrame(rows).assign(p_yes=p)
df.to_csv(ROOT / "results/critq/cross_review.csv", index=False)
df["yes"] = df.p_yes >= 0.5
t = df.groupby(["type", "section", "kind"]).agg(n=("yes", "size"), yes_rate=("yes", "mean"), median_p=("p_yes", "median"))
print(t.unstack("kind").round(3).to_string())
inc_df = df[df.type == "include"]
print("\ninclude questions, all sections:", inc_df.groupby("kind").yes.mean().round(3).to_dict())
nd = inc_df[inc_df.section != "design"]
print("include questions without design:", nd.groupby("kind").yes.mean().round(3).to_dict())
# per review A: is at least one non-design include question 'yes' for the cross article?
g = nd[nd.kind == "cross"].groupby("review_a").yes
print("cross articles for which ALL non-design include questions of A are yes:", round(float(g.all().mean()), 4),
      "| at least one yes:", round(float(g.any().mean()), 4))
