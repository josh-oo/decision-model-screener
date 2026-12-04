"""Overlap of the no-query (dense) screening with the Boolean set, 20 intervention test reviews (paper Table 5).

From the frozen score files only (no new scoring): candidates = top 50,000 by dense rank; passed = p >= the threshold in
results/dense_search/per_review.csv (0.8B, target 0.95, per seed) / 9b_per_review.csv (9B, K=50000). Per review:
Boolean records and abstract-level includes among the candidates, records passed and how many of them are in the
Boolean set. Output: results/dense_search/boolean_overlap.csv; prints macro means (0.8B: mean over seeds).
"""
import pandas as pd, numpy as np
R='runs/final'
pr=pd.read_csv('results/dense_search/per_review.csv'); pr=pr[(pr.split=='test')&(pr.target==0.95)]
p9=pd.read_csv('results/dense_search/9b_per_review.csv'); p9=p9[(p9.K==50000)&(p9.model=='9B')]
def stats(f, t, nbool, ninc):
    d=pd.read_json(f,lines=True); d=d[d.dense_rank<=50000]
    k=d[d.p>=t]
    return dict(cand_bool=d.in_boolean.sum()/nbool, cand_inc=(d.label_abstract==1).sum()/ninc,
                cand_bool_n=d.in_boolean.sum(),
                kept=len(k), kept_bool=k.in_boolean.sum(), kept_bool_share=k.in_boolean.mean(),
                kept_bool_of_set=k.in_boolean.sum()/nbool, rec=(k.label_abstract==1).sum()/ninc,
                cont=(k.label_final==1).sum())
rows=[]
for s in (1,2,3):
    for _,r in pr[pr.seed==s].iterrows():
        x=stats(f'{R}/0.8B_cochrane_lr0.0001_dta_seed{s}/vllm_dense/dense_test_{r.review}_scores.jsonl', r.t_dense, r.boolean_records, r.includes_abs)
        assert x['kept']==r.kept_dense and abs(x['rec']-r.sens_abs_dense)<1e-9
        rows.append(dict(model='0.8B',seed=s,review=r.review,nbool=r.boolean_records,kept_b=r.kept_boolean,**x))
for _,r in p9.iterrows():
    nb=pr[(pr.seed==1)&(pr.review==r.review)].boolean_records.iloc[0]
    x=stats(f'{R}/9B_cochrane_lr0.0001_dta_seed1/vllm_dense100k/dense_test_{r.review}_scores.jsonl', r.boolcut_t, nb, r.includes_abs)
    assert x['kept']==r.boolcut_kept, (r.review, x['kept'], r.boolcut_kept)
    rows.append(dict(model='9B',seed=1,review=r.review,nbool=nb,kept_b=r.boolcut_bool_kept,**x))
df=pd.DataFrame(rows); df.to_csv('results/dense_search/boolean_overlap.csv',index=False)
m=df.groupby(['model','seed']).mean(numeric_only=True).groupby('model').mean()
print(m.T.round(3))
