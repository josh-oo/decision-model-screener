"""Threshold rule comparison on the 17 val and 31 test reviews (user, 2026-12-09): current rule (score keeping 95% of
the pooled val abstract-level includes), macro rule (highest score with macro abstract-level sensitivity >= 95% over the
17 val reviews), and the mean / median over the val reviews of each review's own score at 95% recall. Both fitted on val only; frozen models, existing score files, no new scoring. Test evaluated a second time
(first: fixed_threshold_metrics.py). Metrics per review as there, macro over reviews (0.8B: per-review mean of 3 seeds).
  .venv/bin/python scripts/threshold_rule_compare.py -> results/test_all/threshold_rule_compare.csv
"""
import math
import numpy as np, pandas as pd

R = 'runs/final/'
RUNS = {'0.8B': ['0.8B_cochrane_lr0.0001_dta_cont_seed%d' % i for i in (1, 2, 3)],
        '4B': ['4B_cochrane_lr0.0001_dta_cont_seed1'], '9B': ['9B_cochrane_lr0.0001_dta_cont_seed1']}
LEVELS = {'abs': 'label_abstract', 'content': 'label_final'}


def pooled(inc):
    ps = np.sort(inc.p.values)[::-1]
    return ps[math.ceil(.95 * len(ps)) - 1]


def dots(inc):
    return inc.groupby('review_id').p.apply(lambda s: pooled(s.to_frame('p')))


def macro(inc):
    sens = lambda t: inc.groupby('review_id').p.apply(lambda s: (s >= t).mean()).mean()
    return next(t for t in np.sort(inc.p.unique())[::-1] if sens(t) >= .95)


rows = []
for model, runs in RUNS.items():
    for run in runs:
        v = pd.read_json(R + run + '/vllm/val_scores.jsonl', lines=True)
        t = pd.concat([pd.read_json(R + run + f'/vllm/{s}_scores.jsonl', lines=True) for s in ('test', 'test_other')])
        for rule, f in (('mean of dots', lambda i: dots(i).mean()), ('median of dots', lambda i: dots(i).median()),
                        ('pooled (current)', pooled), ('macro', macro)):
            thr = f(v[v.label_abstract == 1])
            for split, data in (('val', v), ('test', t)):
              for rid, d in data.groupby('review_id'):
                keep = d.p >= thr
                for lev, col in LEVELS.items():
                    y = d[col] == 1
                    if not y.any():
                        continue
                    tp, fp, fn, tn = (keep & y).sum(), (keep & ~y).sum(), (~keep & y).sum(), (~keep & ~y).sum()
                    rows.append(dict(model=model, run=run, split=split, rule=rule, threshold=thr, review_id=rid, level=lev,
                                     sens=tp / (tp + fn) * 100, spec=tn / (tn + fp) * 100,
                                     prec=tp / (tp + fp) * 100 if tp + fp else 0.0, removed=(~keep).mean() * 100))
x = pd.DataFrame(rows)
per = x.groupby(['split', 'model', 'rule', 'review_id', 'level'])[['threshold', 'sens', 'spec', 'prec', 'removed']].mean().reset_index()
out = per.groupby(['split', 'level', 'model', 'rule'], sort=False).agg(threshold=('threshold', 'mean'), sens=('sens', 'mean'),
                                                  below95=('sens', lambda s: (s < 95 - 1e-9).sum()), spec=('spec', 'mean'),
                                                  prec=('prec', 'mean'), removed=('removed', 'mean'), reviews=('sens', 'size'))
out.round(3).to_csv('results/test_all/threshold_rule_compare.csv')
print(out.round(1).to_string())
