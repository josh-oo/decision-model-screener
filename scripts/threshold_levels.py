"""Is the threshold less review-dependent at the content level? (FINDINGS entry 79.) (1) Spread over reviews of the
per-review score at 95% recall, abstract vs content level (results/test_all/threshold95_per_review.csv, from
scripts/plot_threshold95.py). (2) One threshold fitted on val at each level (macro rule), applied to test at the same
level. (3) Spearman of the abstract-level score at 95% recall with the review's share of abstract-only includes.
Cached scores of the frozen continued-adapter models; nothing scored, nothing chosen from it (post hoc).
  .venv/bin/python scripts/threshold_levels.py
"""
import math, sys
import numpy as np, pandas as pd
sys.path.insert(0, 'scripts'); from threshold_rule import macro_threshold_df
R = 'runs/final/'
RUNS = {'0.8B': [f'0.8B_cochrane_lr0.0001_dta_cont_seed{s}' for s in (1, 2, 3)],
        '4B': ['4B_cochrane_lr0.0001_dta_cont_seed1'], '9B': ['9B_cochrane_lr0.0001_dta_cont_seed1']}
LEV = {'abs': 'label_abstract', 'content': 'label_final'}
logit = lambda p: np.log(np.clip(p, 1e-6, 1 - 1e-6) / (1 - np.clip(p, 1e-6, 1 - 1e-6)))

per = pd.read_csv('results/test_all/threshold95_per_review.csv')
print('== spread over reviews of the per-review score at 95% recall (reviews with a content-level include only) ==')
for (split, model), g in per.groupby(['split', 'model'], sort=False):
    g = g.dropna(subset=['content'])
    row = [f'{split:4s} {model:4s} n={len(g)}']
    for lev in LEV:
        v = g[lev].values
        q1, med, q3 = np.percentile(v, [25, 50, 75])
        row.append(f'{lev}: mean {v.mean():.2f} sd {v.std(ddof=1):.2f} median {med:.2f} IQR {q3-q1:.2f} '
                   f'range {v.min():.2f}-{v.max():.2f} | logit sd {logit(v).std(ddof=1):.2f} IQR '
                   f'{np.subtract(*np.percentile(logit(v), [75, 25])):.2f}')
    d = g['content'] - g['abs']
    row.append(f'content>abs in {(d > 0).sum()}/{len(g)}')
    print('\n   '.join(row))

print('\n== fixed threshold fitted on val at each level (macro rule), applied to test at the same level ==')
for model, runs in RUNS.items():
    out = {}
    for run in runs:
        val = pd.read_json(R + run + '/vllm/val_scores.jsonl', lines=True)
        test = pd.concat([pd.read_json(R + run + f'/vllm/{s}_scores.jsonl', lines=True) for s in ('test', 'test_other')])
        for lev, col in LEV.items():
            t = macro_threshold_df(val[val[col] == 1])
            for name, df in (('val', val), ('test', test)):
                revs = [r for r, g in df.groupby('review_id') if g[col].sum() > 0]
                sens = np.array([(g.p[g[col] == 1] >= t).mean() for r, g in df.groupby('review_id') if r in revs])
                rem = np.array([(g.p < t).mean() for r, g in df.groupby('review_id') if r in revs])
                nk = np.array([g[col].sum() for r, g in df.groupby('review_id') if r in revs])
                # a review can miss 95% only if it loses more includes than floor(0.05k)
                out.setdefault((lev, name), []).append((t, sens.mean(), sens.std(ddof=1), (sens < .95).sum(), len(revs), rem.mean(), np.median(nk), sens.min()))
    for (lev, name), v in out.items():
        m = np.mean(np.array(v, dtype=float), axis=0)
        print(f'{model:4s} {lev:7s} {name:4s} thr {m[0]:.3f} sens mean {100*m[1]:.1f} sd {100*m[2]:.1f} min {100*m[7]:.1f} '
              f'reviews<95% {m[3]:.1f}/{m[4]:.0f} removed {100*m[5]:.1f} median includes/review {m[6]:.0f}')

print('\n== abstract-level score at 95% recall vs share of abstract-only includes (Spearman, bootstrap CI over reviews) ==')
rho = lambda a, b: pd.Series(a).rank().corr(pd.Series(b).rank())
t = pd.concat([pd.read_json(R + RUNS['9B'][0] + f'/vllm/{s}_scores.jsonl', lines=True) for s in ('val', 'test', 'test_other')])
g = t.groupby('review_id').agg(n=('p', 'size'), k_abs=('label_abstract', 'sum'), k_con=('label_final', 'sum'))
g['share_absonly'] = 1 - g.k_con / g.k_abs
g['prev'] = g.k_abs / g.n
rng = np.random.default_rng(0)
for (split, model), x in per.groupby(['split', 'model'], sort=False):
    x = x.set_index('review_id').join(g)
    v = x[['abs', 'share_absonly']].values
    bs = [rho(*v[rng.integers(0, len(v), len(v))].T) for _ in range(10000)]
    print(f"{split:4s} {model:4s} n={len(x)} share abstract-only {rho(*v.T):+.2f} [{np.nanpercentile(bs, 2.5):+.2f}, "
          f"{np.nanpercentile(bs, 97.5):+.2f}]; number of includes {rho(x['abs'].values, x.k_abs.values):+.2f}; "
          f"share of includes {rho(x['abs'].values, x.prev.values):+.2f}")
x = g.loc[per[per.split == 'test'].review_id.unique()]
print(f"test: includes per review, median abs {x.k_abs.median():.0f} content {x.k_con[x.k_con > 0].median():.0f}; "
      f"reviews with fewer than 20 includes: abs {(x.k_abs < 20).sum()}/{len(x)}, content {((x.k_con < 20) & (x.k_con > 0)).sum()}/{(x.k_con > 0).sum()}")
