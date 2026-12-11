"""Classification metrics at the threshold fixed in advance (rule of paper/NOTES.md 2026-12-09, thresholds as in
scripts/fixed_threshold_test.py): per model, the highest score at which the 17 val reviews keep on average 95% of their
abstract-level includes, applied unchanged to the 31 test reviews (test + test_other) of the frozen continued-adapter models.
From existing score files, no new scoring.

Per review and label level: sensitivity, specificity, precision, F1, share of records removed. Content level only over
the reviews with at least one content-level include (28 of 31). Macro mean over reviews (0.8B: per-review mean over
the three seeds first) with a 95% bootstrap CI over reviews (10,000 resamples, seed 0).
  .venv/bin/python scripts/fixed_threshold_metrics.py
  -> results/test_all/fixed_threshold_metrics.csv (macro + CI), fixed_threshold_per_review.csv
"""
import math
import numpy as np, pandas as pd
import sys; sys.path.insert(0, 'scripts'); from threshold_rule import macro_threshold_df  # noqa: E402

R = 'runs/final/'
RUNS = {'0.8B': ['0.8B_cochrane_lr0.0001_dta_cont_seed1', '0.8B_cochrane_lr0.0001_dta_cont_seed2',
                 '0.8B_cochrane_lr0.0001_dta_cont_seed3'],
        '4B': ['4B_cochrane_lr0.0001_dta_cont_seed1'], '9B': ['9B_cochrane_lr0.0001_dta_cont_seed1']}
LEVELS = {'abs': 'label_abstract', 'content': 'label_final'}
METRICS = ['sens', 'spec', 'prec', 'f1', 'removed']


def per_review(run):
    v = pd.read_json(R + run + '/vllm/val_scores.jsonl', lines=True)
    thr = macro_threshold_df(v[v.label_abstract == 1])
    t = pd.concat([pd.read_json(R + run + f'/vllm/{s}_scores.jsonl', lines=True) for s in ('test', 'test_other')])
    rows = []
    for rid, d in t.groupby('review_id'):
        keep = d.p >= thr
        for lev, col in LEVELS.items():
            y = d[col] == 1
            if not y.any():
                continue
            tp, fp = (keep & y).sum(), (keep & ~y).sum()
            fn, tn = (~keep & y).sum(), (~keep & ~y).sum()
            prec = tp / (tp + fp) if tp + fp else 0.0
            sens = tp / (tp + fn)
            rows.append(dict(review_id=rid, level=lev, sens=sens * 100, spec=tn / (tn + fp) * 100, prec=prec * 100,
                             f1=(2 * prec * sens / (prec + sens) * 100) if prec + sens else 0.0,
                             removed=(~keep).mean() * 100, threshold=thr))
    return pd.DataFrame(rows)


rng = np.random.default_rng(0)
per, out = [], []
for model, runs in RUNS.items():
    x = pd.concat([per_review(r).assign(seed=i + 1) for i, r in enumerate(runs)])
    x = x.groupby(['review_id', 'level'])[METRICS].mean().reset_index()  # mean over seeds per review
    per.append(x.assign(model=model))
    for lev, g in x.groupby('level'):
        a = g[METRICS].values
        boot = np.array([a[rng.integers(0, len(a), len(a))].mean(0) for _ in range(10_000)])
        lo, hi = np.percentile(boot, [2.5, 97.5], axis=0)
        for j, m in enumerate(METRICS):
            out.append(dict(model=model, level=lev, metric=m, reviews=len(a), mean=a[:, j].mean(), ci_lo=lo[j],
                            ci_hi=hi[j], median=np.median(a[:, j]), q1=np.percentile(a[:, j], 25),
                            q3=np.percentile(a[:, j], 75), min=a[:, j].min(), max=a[:, j].max()))
df = pd.DataFrame(out).round(1)
df.to_csv('results/test_all/fixed_threshold_metrics.csv', index=False)
pd.concat(per).round(2).to_csv('results/test_all/fixed_threshold_per_review.csv', index=False)
# check against results/test_all/fixed_threshold.csv (sensitivity and removed, macro)
ref = pd.read_csv('results/test_all/fixed_threshold.csv').set_index('model')
for model, key in (('0.8B', '0.8B mean'), ('4B', '4B'), ('9B', '9B')):
    got = df.set_index(['model', 'level', 'metric'])['mean']
    for m, lev, c in (('sens', 'abs', 'sens_abs'), ('sens', 'content', 'sens_content'), ('removed', 'abs', 'removed')):
        assert abs(got[model, lev, m] - ref.loc[key, c]) <= 0.15, (model, m, lev, got[model, lev, m], ref.loc[key, c])
print(df.pivot_table(index=['level', 'metric'], columns='model', values=['mean', 'ci_lo', 'ci_hi', 'median']).to_string())
