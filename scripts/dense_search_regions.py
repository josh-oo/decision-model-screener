"""Region counts for the search figure of the paper: Boolean search (B), dense search top 50,000 (D), and the records
the reviewer reads behind the 0.8B (M8) and the 9B (M9) model on the dense search (both subsets of D). 20 intervention
test reviews, from the frozen score files (no new scoring). Records are (review, PMID) pairs summed over reviews;
includes = CLEF TAR abstract-level includes (only records of B have labels). Thresholds: per_review.csv t_dense (0.8B,
target 0.95, per seed), threshold_rule.json (9B, same rule, scripts/dense_threshold_rule.py). 0.8B: each region counted per seed, then the mean of the
three seeds. Records outside B have no CLEF label; for them, `listed` counts the records on the review's Cochrane
reference lists (included, excluded after full text, awaiting, ongoing; scripts/dense_unjudged_cochrane.py,
results/dense_search/unjudged_cochrane.csv): they reached full text, so by CLEF's rule they are abstract-level
includes (a lower bound on the includes there). Output: results/dense_search/regions.csv and printed table.
"""
import pandas as pd
R = 'runs/final'
pr = pd.read_csv('results/dense_search/per_review.csv'); pr = pr[(pr.split == 'test') & (pr.target == 0.95)]
p9 = pd.read_csv('results/dense_search/9b_per_review.csv'); p9 = p9[(p9.K == 50000) & (p9.model == '9B')]
revs = sorted(pr.review.unique())
import json
T9 = json.load(open('results/dense_search/threshold_rule.json'))['9B K=50000']  # same rule as the 0.8B (NOTES 2026-11-29)
b = pd.read_json(f'{R}/0.8B_cochrane_lr0.0001_dta_seed1/vllm/test_scores.jsonl', lines=True)
b = b[b.review_id.isin(revs)]
B = set(zip(b.review_id, b.record_id))
INC = {k for k, l in zip(zip(b.review_id, b.record_id), b.label_abstract) if l == 1}
u = pd.read_csv('results/dense_search/unjudged_cochrane.csv', dtype={'pmid': str}); u = u[u.split == 'test']
LISTED = {(r, 'pmid:' + p) for r, p in zip(u.review, u.pmid)}
LISTED_INC = {(r, 'pmid:' + p) for r, p, g in zip(u.review, u.pmid, u.group) if g == 'included'}
D, M9, M8 = set(), set(), {1: set(), 2: set(), 3: set()}
for rid in revs:
    d = pd.read_json(f'{R}/9B_cochrane_lr0.0001_dta_seed1/vllm_dense100k/dense_test_{rid}_scores.jsonl', lines=True)
    d = d[d.dense_rank <= 50000]
    D |= {(rid, x) for x in d.record_id}
    M9 |= {(rid, x) for x in d.record_id[d.p >= T9]}
    for s in M8:
        d = pd.read_json(f'{R}/0.8B_cochrane_lr0.0001_dta_seed{s}/vllm_dense/dense_test_{rid}_scores.jsonl', lines=True)
        d = d[d.dense_rank <= 50000]
        t = pr[(pr.seed == s) & (pr.review == rid)].t_dense.iloc[0]
        M8[s] |= {(rid, x) for x in d.record_id[d.p >= t]}
assert M9 <= D and all(m <= D for m in M8.values()) and LISTED <= D - B
rows = []
for s, m8 in M8.items():
    regions = {'B only': B - D}
    for inb, bname in ((True, 'B&D'), (False, 'D only')):
        base = (D & B) if inb else (D - B)
        regions[f'{bname}, no model'] = base - m8 - M9
        regions[f'{bname}, 0.8B only'] = (base & m8) - M9
        regions[f'{bname}, 9B only'] = (base & M9) - m8
        regions[f'{bname}, 0.8B and 9B'] = base & m8 & M9
    for k, v in regions.items():
        rows.append(dict(seed=s, region=k, records=len(v), includes=len(v & INC), listed=len(v & LISTED),
                         listed_included=len(v & LISTED_INC)))
df = pd.DataFrame(rows); df.to_csv('results/dense_search/regions.csv', index=False)
m = df.groupby('region', sort=False)[['records', 'includes', 'listed', 'listed_included']].mean().round(0).astype(int)
print(m); print('totals', m.sum().to_dict(), {'B': len(B), 'D': len(D), 'inc': len(INC), 'M9': len(M9)})
