"""One threshold rule for the dense setting (paper/NOTES.md decision 2026-11-29): the score that keeps 95% of the
abstract-level includes of the 17 val reviews (pooled), where val includes the dense search (top K) does not find count
as missed. Needs only each model's val scores of the includes (from the Boolean-set val scoring): a record's score does
not depend on which search found it.

Prints the thresholds (0.8B as a check against its frozen dense-fitted values in per_review.csv; 9B for K = 50k and
100k) and applies the 9B ones to its existing test scores of the dense search (no new scoring). Includes: CLEF TAR
abstract / content level of the Boolean set; records outside it count as not relevant.
Output: results/dense_search/threshold_rule.json, results/dense_search/9b_rule_per_review.csv.
"""
import json, math
from pathlib import Path

import numpy as np
import pandas as pd

R = Path('runs/final')
OUT = Path('results/dense_search')
RUNS = {'0.8B s1': '0.8B_cochrane_lr0.0001_dta_seed1', '0.8B s2': '0.8B_cochrane_lr0.0001_dta_seed2',
        '0.8B s3': '0.8B_cochrane_lr0.0001_dta_seed3', '9B': '9B_cochrane_lr0.0001_dta_seed1'}


def threshold(found_p, n, target=0.95):
    ps = sorted(found_p, reverse=True) + [-np.inf] * (n - len(found_p))
    return float(ps[math.ceil(target * n) - 1])


def top_pmids(rid, k):
    z = np.load(f'runs/expansion_dense/hyde-llama__{rid}.npz')
    return {f'pmid:{p}' for p in z['pmid'][:k]}


val_ids = sorted(pd.read_json(R / RUNS['9B'] / 'vllm/val_scores.jsonl', lines=True).review_id.unique())
thr = {}
for k in (50_000, 100_000):
    top = {rid: top_pmids(rid, k) for rid in val_ids}
    for name, run in RUNS.items():
        v = pd.read_json(R / run / 'vllm/val_scores.jsonl', lines=True)
        inc = v[v.label_abstract == 1]
        found = [p for r, x, p in zip(inc.review_id, inc.record_id, inc.p) if x in top[r]]
        thr[f'{name} K={k}'] = threshold(found, len(inc))
        print(f'{name:8s} K={k:>7,}: {len(found)} of {len(inc)} val includes found, threshold {thr[f"{name} K={k}"]:.4f}')
(OUT / 'threshold_rule.json').write_text(json.dumps(thr, indent=1))

# 9B on the test reviews, existing scores of the top 100k (the first 50k by dense rank = the 50k set)
rows = []
for f in sorted((R / RUNS['9B'] / 'vllm_dense100k').glob('dense_test_*_scores.jsonl')):
    d = pd.read_json(f, lines=True)
    rid = d.review_id.iloc[0]
    for k in (50_000, 100_000):
        c = d[d.dense_rank <= k]
        kept = c[c.p >= thr[f'9B K={k}']]
        b = pd.read_json(R / RUNS['9B'] / 'vllm/test_scores.jsonl', lines=True) if not rows else bset
        bset = b
        bb = b[b.review_id == rid]
        n_abs, n_con = int((bb.label_abstract == 1).sum()), int((bb.label_final == 1).sum())
        rows.append(dict(review=rid, K=k, kept=len(kept), kept_boolean=int(kept.in_boolean.sum()),
                         kept_unjudged=int((~kept.in_boolean).sum()),
                         sens_abs=(kept.label_abstract == 1).sum() / n_abs,
                         sens_content=(kept.label_final == 1).sum() / n_con if n_con else np.nan))
df = pd.DataFrame(rows)
df.to_csv(OUT / '9b_rule_per_review.csv', index=False)
print(df.groupby('K')[['kept', 'kept_boolean', 'kept_unjudged', 'sens_abs', 'sens_content']].mean().round(3))
