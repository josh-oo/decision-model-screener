"""Venn numbers for Table/Figure 5: Boolean search vs no-query search (top 50k), and the records the reviewer reads
behind the model in each setting. 20 intervention test reviews, from the frozen score files only (no new scoring).
Thresholds as in results/dense_search/per_review.csv (0.8B, target 0.95: t_boolean / t_dense per seed and review) and
9b_per_review.csv (9B: boolcut_t for both settings). Mean per review (0.8B: mean over seeds). Includes: abstract level.
Totals per region of the Venn of the two searches: what the reviewer reads with each search.
Output: results/dense_search/venn.csv (per review) and printed means.
"""
import pandas as pd
R = 'runs/final'
pr = pd.read_csv('results/dense_search/per_review.csv'); pr = pr[(pr.split == 'test') & (pr.target == 0.95)]
p9 = pd.read_csv('results/dense_search/9b_per_review.csv'); p9 = p9[(p9.K == 50000) & (p9.model == '9B')]
runs = [('0.8B', s, f'0.8B_cochrane_lr0.0001_dta_seed{s}', 'vllm_dense') for s in (1, 2, 3)] + \
       [('9B', 1, '9B_cochrane_lr0.0001_dta_seed1', 'vllm_dense100k')]
rows = []
for model, seed, run, dd in runs:
    b_all = pd.read_json(f'{R}/{run}/vllm/test_scores.jsonl', lines=True)
    for rid in sorted(pr.review.unique()):
        if model == '0.8B':
            r = pr[(pr.seed == seed) & (pr.review == rid)].iloc[0]; tb, td = r.t_boolean, r.t_dense
        else:
            tb = td = p9[p9.review == rid].boolcut_t.iloc[0]
        b = b_all[b_all.review_id == rid]
        d = pd.read_json(f'{R}/{run}/{dd}/dense_test_{rid}_scores.jsonl', lines=True)
        d = d[d.dense_rank <= 50000]
        inc = set(b.record_id[b.label_abstract == 1])
        B, D = set(b.record_id), set(d.record_id)
        assert D & B == set(d.record_id[d.in_boolean])
        RB, RD = set(b.record_id[b.p >= tb]), set(d.record_id[d.p >= td])
        if model == '0.8B':
            assert len(RB) == r.kept_boolean and len(RD) == r.kept_dense
        rows.append(dict(model=model, seed=seed, review=rid,
                         bool_only=len(B - D), both=len(B & D), dense_only=len(D - B),
                         inc=len(inc), inc_both=len(inc & D), inc_bool_only=len(inc - D),
                         readB_only=len(RB - RD), read_both=len(RB & RD), readD_only=len(RD - RB),
                         readD_only_bool=len((RD - RB) & B), readD_only_out=len(RD - B),
                         inc_readB=len(inc & RB), inc_readD=len(inc & RD), inc_read_both=len(inc & RB & RD),
                         # reading by the region of panel (a) the record was found in
                         readB_boolonly=len(RB - D), readB_both=len(RB & D),
                         readD_both=len(RD & B), readD_denseonly=len(RD - B),
                         incB_boolonly=len(inc & RB - D), incB_both=len(inc & RB & D), incD_both=len(inc & RD)))
df = pd.DataFrame(rows); df.to_csv('results/dense_search/venn.csv', index=False)
print(df.groupby(['model', 'seed']).mean(numeric_only=True).groupby('model').mean().T.round(1))
print('totals over the 20 reviews (0.8B: mean over seeds)')
print(df.groupby(['model', 'seed']).sum(numeric_only=True).groupby('model').mean().T.round(0))
