"""Reviewer effort vs K in the dense search (exploratory, user 2026-11-30): old 9B (merge + new adapter) scores of the top
100k candidates of the 20 test reviews (FINDINGS 43). Records read = candidates in the top K with p >= 0.217 (the 9B
dense threshold at K = 50k, fixed for every K); recall of the Boolean-search includes (CLEF TAR abstract and content
level). Read off test, so it cannot choose K (frozen at 50k). Also computes the val-rule threshold per K (not plotted).
Output: results/dense_search/effort_vs_k.png (+ table on stdout).
"""
import math, glob, numpy as np, pandas as pd
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
R='runs/final/9B_cochrane_lr0.0001_dta_seed1'
v=pd.read_json(f'{R}/vllm/val_scores.jsonl',lines=True); vinc=v[v.label_abstract==1]
vrank={}
for rid in vinc.review_id.unique():
    z=np.load(f'runs/expansion_dense/hyde-llama__{rid}.npz'); vrank[rid]={f'pmid:{p}':i+1 for i,p in enumerate(z['pmid'][:100000])}
vinc=vinc.assign(rank=[vrank[r].get(x,10**9) for r,x in zip(vinc.review_id,vinc.record_id)])
d=pd.concat(pd.read_json(f,lines=True) for f in sorted(glob.glob(f'{R}/vllm_dense100k/dense_test_*_scores.jsonl')))
b=pd.read_json(f'{R}/vllm/test_scores.jsonl',lines=True)
nab=b[b.label_abstract==1].groupby('review_id').size(); nfin=b[b.label_final==1].groupby('review_id').size()
ids=sorted(d.review_id.unique())
Ks=[1000,2000,3000,5000,7500]+list(range(10000,100001,5000))
rows=[]
for K in Ks:
    ps=sorted(vinc[vinc['rank']<=K].p,reverse=True)+[-np.inf]*((vinc['rank']>K).sum())
    t=ps[math.ceil(.95*len(ps))-1]
    s=d[(d.dense_rank<=K)&(d.p>=t)]
    g=s.groupby('review_id')
    read=g.size().reindex(ids,fill_value=0)
    ra=(s[s.label_abstract==1].groupby('review_id').size().reindex(ids,fill_value=0)/nab.reindex(ids)).mean()*100
    rf=(s[s.label_final==1].groupby('review_id').size()/nfin).reindex([i for i in ids if nfin.get(i,0)>0]).fillna(0).mean()*100
    unj=(s.label_abstract==-1).groupby(s.review_id).sum().reindex(ids,fill_value=0)
    f=d[(d.dense_rank<=K)&(d.p>=0.217)]
    fr=f.groupby('review_id').size().reindex(ids,fill_value=0).mean()
    fa=(f[f.label_abstract==1].groupby('review_id').size().reindex(ids,fill_value=0)/nab.reindex(ids)).mean()*100
    fin=f[f.label_final==1].groupby('review_id').size()
    ff=(fin/nfin).reindex([i for i in ids if nfin.get(i,0)>0]).fillna(0).mean()*100
    fb=(f.label_abstract!=-1).groupby(f.review_id).sum().reindex(ids,fill_value=0).mean()
    rows.append(dict(K=K,fix_fin=ff,fix_bool=fb,fix_read=fr,fix_abs=fa,thr=t,read=read.mean(),unjudged=unj.mean(),rec_abs=ra,rec_fin=rf))
r=pd.DataFrame(rows); print(r.round(3).to_string(index=False))
r=r[r.K>=1000]
B,G='tab:blue','tab:green'
fig,(a1,a2)=plt.subplots(1,2,figsize=(11,4.2))
a1.plot(r.K/1000,r.fix_read,'^-',c=G,label='all records read')
a1.plot(r.K/1000,r.fix_bool,'^--',c=G,mfc='white',label='of these: in the Boolean search (judged)')
a1.set_yscale('log'); a1.set_xlabel('K, dense candidates per review (thousands)'); a1.set_ylabel('records the reviewer reads (mean per review)')
a1.axvline(50,color='grey',ls=':'); a1.legend(fontsize=8)
a2.plot(r.K/1000,r.fix_abs,'^-',c=G,label='abstract level')
a2.plot(r.K/1000,r.fix_fin,'^--',c=G,mfc='white',label='content level')
a2.set_xlabel('K (thousands)'); a2.set_ylabel('recall of Boolean-search includes (%)')
a2.axvline(50,color='grey',ls=':'); a2.legend(fontsize=8)
fig.suptitle('Old 9B, dense search, 20 test reviews. threshold fixed at p >= 0.217',fontsize=10)
fig.tight_layout(); fig.savefig('results/dense_search/effort_vs_k.png',dpi=120)
