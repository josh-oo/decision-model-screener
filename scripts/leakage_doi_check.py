"""Does a training record share a DOI with a validation or test record of the paper? The leakage guard matched by PMID
and title only, because the PubMed parser of the release never stored DOIs. DOIs from the local PubMed baseline 2026
(whole baseline, 12 processes, several minutes). Reads data/release/rows/{cochrane,dta}/train.meta.jsonl and the CLEF TAR qrels.

  .venv/bin/python scripts/leakage_doi_check.py results/leakage_doi > results/leakage_doi/report.txt
"""
import json,re,gzip,glob,sys
from multiprocessing import Pool
from pathlib import Path
S=Path(sys.argv[1]); R=Path('data/release/rows')
def ids(p): return [json.loads(l) for l in open(p)]
train={}
for st in ('cochrane','dta'):
    for m in ids(R/st/'train.meta.jsonl'): train.setdefault(m['record_id'].removeprefix('pmid:'),set()).add((st,m['review_id']))
held={}
from collections import defaultdict
root=Path('data/release/raw/clef_tar')
sys.path.insert(0,'release')
import os
from screener import data
for split in ('val','test'):
    for cfg in data.CLEF2019[split]:
        for (r,p),y in data.qrels(root/cfg['qrels'].format('abs')).items():
            if r in cfg['reviews']: held.setdefault(p,[]).append((r,int(y)))
want=set(train)|set(held)
A=re.compile(rb'<PubmedArticle>(.*?)</PubmedArticle>',re.S); P=re.compile(rb'<PMID[^>]*>(\d+)<')
RL=re.compile(rb'<(?:ReferenceList|CommentsCorrectionsList)>.*?</(?:ReferenceList|CommentsCorrectionsList)>',re.S)
D=re.compile(rb'(?:IdType|EIdType)="doi"[^>]*>([^<]+)<'); T=re.compile(rb'<ArticleTitle[^>]*>(.*?)</ArticleTitle>',re.S)
def f(path):
    out=[]
    for m in A.finditer(gzip.open(path).read()):
        a=m.group(1); p=P.search(a).group(1).decode()
        if p in want:
            a=RL.sub(b'',a); t=T.search(a)
            out.append((p,sorted({d.decode().strip().lower() for d in D.findall(a)}),re.sub('<[^>]+>','',t.group(1).decode()) if t else ''))
    return out
if __name__=='__main__':
    got={}
    with Pool(12) as pool:
        for o in pool.imap_unordered(f,sorted(glob.glob('data/raw/pubmed_baseline/*.gz'))):
            for p,d,t in o: got[p]=(d,t)
    json.dump(got,open(S/'doi.json','w'))
    print('train',len(train),'held',len(held),'pmid overlap',len(set(train)&set(held)))
    for n,s in (('train',train),('held',held)): print(n,'in baseline',sum(p in got for p in s),'with doi',sum(bool(got.get(p,([],))[0]) for p in s))
    hd=defaultdict(set)
    for p in held:
        for d in got.get(p,([],))[0]: hd[d].add(p)
    hits=[(p,q,d) for p in train for d in got.get(p,([],))[0] for q in hd.get(d,())]
    print('train records sharing a DOI with a held-out record:',len(hits))
    for p,q,d in hits: print(p,q,d,sorted(train[p]),held[q],'|',got[p][1][:90],'|',got[q][1][:90])
