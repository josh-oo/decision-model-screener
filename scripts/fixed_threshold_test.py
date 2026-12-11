"""Threshold fixed in advance (paper/evaluation.tex; rule of paper/NOTES.md 2026-12-09, scripts/threshold_rule.py): per
model, the highest score at which the 17 val reviews keep on average 95% of their abstract-level includes, applied unchanged to the 31 test reviews (test +
test_other) of the frozen continued-adapter models. From existing score files, no new scoring.
Per review: sensitivity (abstract / content level) and share of records below the threshold (workload removed).
  .venv/bin/python scripts/fixed_threshold_test.py   -> results/test_all/fixed_threshold.csv
"""
import math
import numpy as np, pandas as pd
import sys; sys.path.insert(0, 'scripts'); from threshold_rule import macro_threshold_df  # noqa: E402

R = 'runs/final/'
RUNS = {'0.8B s1': '0.8B_cochrane_lr0.0001_dta_cont_seed1', '0.8B s2': '0.8B_cochrane_lr0.0001_dta_cont_seed2',
        '0.8B s3': '0.8B_cochrane_lr0.0001_dta_cont_seed3', '4B': '4B_cochrane_lr0.0001_dta_cont_seed1',
        '9B': '9B_cochrane_lr0.0001_dta_cont_seed1'}
out = []
for name, run in RUNS.items():
    v = pd.read_json(R + run + '/vllm/val_scores.jsonl', lines=True)
    thr = macro_threshold_df(v[v.label_abstract == 1])
    t = pd.concat([pd.read_json(R + run + f'/vllm/{s}_scores.jsonl', lines=True) for s in ('test', 'test_other')])
    rows = []
    for rid, d in t.groupby('review_id'):
        keep = d.p >= thr
        rows.append(dict(sens_abs=keep[d.label_abstract == 1].mean() * 100,
                         sens_content=keep[d.label_final == 1].mean() * 100 if (d.label_final == 1).any() else np.nan,
                         removed=(~keep).mean() * 100))
    x = pd.DataFrame(rows)
    out.append(dict(model=name, threshold=f'{thr:.4f}', reviews=len(x), sens_abs=x.sens_abs.mean(),
                    sens_content=x.sens_content.mean(), removed=x.removed.mean(), below95_abs=int((x.sens_abs < 95).sum()),
                    below95_content=int((x.sens_content < 95).sum()),
                    pooled_sens_abs=(t[t.label_abstract == 1].p >= thr).mean() * 100,
                    pooled_sens_content=(t[t.label_final == 1].p >= thr).mean() * 100, pooled_removed=(t.p < thr).mean() * 100))
df = pd.DataFrame(out).round(1)
m = df[df.model.str.startswith('0.8B')].mean(numeric_only=True).round(1)
df = pd.concat([df, pd.DataFrame([{'model': '0.8B mean', **m}])])
df.to_csv('results/test_all/fixed_threshold.csv', index=False)
print(df.to_string(index=False))
