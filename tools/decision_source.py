"""Validation only. Source structure, cross-sentence omissions and semantic neighbours."""
from pathlib import Path
from collections import Counter
import re,json
import numpy as np
from sklearn.metrics.pairwise import rbf_kernel
from spanver.v7_inputs import nested_graph
from spanver.support_windows import _HEADER,_SIGNALS,words,content
from spanver.claim_inference import claims
from spanver.compact_claims import span
from tools.expert_study import prepare,overall_inputs,views,tune,choose,check,summarize
from tools.dev_local import learner

def block(text):
    return {w for w in content(words(text)) if len(w)>=3 or w.isnumeric()}

def structure(r):
    a,d=r['model_output'],r['document_text']
    docs=[q.strip() for q in _HEADER.split(d) if q.strip()]
    units=[(j,block(s)) for j,doc in enumerate(docs) for _,_,s in claims(doc)]
    parts=[block(s) for l,h,s in claims(a)]
    all_a=block(a)
    dc=Counter(w for j,b in units for w in b)
    central={w for w in dc if dc[w]>=2}
    topical=set(sorted(dc,key=lambda w:(-dc[w],w))[:8])
    def stats(v):
        x=np.asarray(v or [0])
        return [x.min(),x.max(),x.mean(),x.std(),(x==0).mean(),(x>.5).mean()]
    def ratio(b,c):
        return len(b&c)/max(1,len(b))
    groups=[block(d) for d in docs]
    z=[len(docs),len(units),len(parts),len(all_a),len(central),len(dc),len(topical),
       ratio(all_a,central),ratio(central,all_a),ratio(all_a,topical),ratio(topical,all_a)]
    for bags in (groups,[b for j,b in units]):
        for concept in (all_a,topical):
            z.extend(stats([ratio(concept,b) for b in bags]))
            z.extend(stats([ratio(b,concept) for b in bags]))
    positions=[]
    for b in parts:
        relevance=[ratio(b,s) for j,s in units] or [0.]
        peak=int(np.argmax(relevance))
        strongest=units[peak][1] if units else set()
        surrounding=set().union(*(s for j,s in units[max(0,peak-1):peak+2]))
        positions.append([max(relevance),peak/max(1,len(units)),ratio(b,surrounding),
                          ratio(strongest,all_a),ratio(surrounding-all_a,central),ratio(b,central),
                          ratio(b-set(dc),b),int(max(relevance)==0)])
    for v in zip(*positions):
        z.extend(stats(list(v)))
    z.extend(stats([max((ratio(b,p) for p in parts),default=0.) for j,b in units if b&central]))
    z.extend(stats([dc[w] for w in all_a]))
    z.extend(stats([dc[w] for w in dc if w not in all_a]))
    for pattern in _SIGNALS:
        z.extend([len(pattern.findall(a)),len(pattern.findall(_HEADER.sub('',d)))])
    return z

def posterior(X,gap,s,y,A,ids):
    K=0.
    for x in (X,gap,s):
        z=np.clip((x-x[A].mean(0))/np.maximum(x[A].std(0),1.e-6),-3.,3.)
        K=K+rbf_kernel(z,z[A],gamma=.45/z.shape[1])/3.
    # Kernel ridge with train-only centering on source-independent cases.
    prior=y[A].mean(0)
    alpha=np.linalg.solve(K[A]+.70*np.eye(len(A)),y[A]-prior)
    reg=np.maximum(.01,K[ids]@alpha+prior)
    reg=reg/reg.sum(axis=1)[:,None]
    m=learner().fit(np.c_[s,X][A],np.argmax(y[A],axis=1))
    return reg,m.predict_proba(np.c_[s,X][ids])

def main():
    rows,bundle,tables,sem=prepare(True)
    X,y=overall_inputs(sem)
    y=np.eye(3)[y]
    structure_x=np.array([structure(r) for r in rows])
    gap=np.load('out/semantic-gap.npz',allow_pickle=False)
    first=np.unique(gap['owner'][:,0],return_index=True)[1]
    log=[]
    for chain in nested_graph(rows[:551])['chains']:
        k=chain['outer_fold']
        a=[i for i,r in enumerate(rows[:551]) if r['pair_id'] in set(chain['A_fit_ids'])]
        c,v=views(k,'c'),views(k,'v')
        ids=[d['i'] for d in c+v]
        kr,tree=posterior(X,gap['inputs'][first],structure_x,y,a,ids)
        result={}
        for mode,probs in [('topical',tree),('kernel',kr),('mixed',.5*(kr+tree)),('bypass',.5*(kr+tree))]:
            pred=[]
            for i,d,p in zip(ids,c+v,probs):
                if d['direct'] is not None:
                    items=[(s,1.) for s in d['direct']]
                elif d['base']:
                    w=.55*d['q']+.28*(1.-p[0])+.17*p[2]
                    items=[(s,w) for s in d['base']]
                elif mode=='bypass' and p[2]>.30:
                    items=[(span(0,len(rows[i]['model_output'])-1,p[2]),p[2])]
                else:
                    items=[]
                pred.append(items)
            for cap in (.27,.30):
                cut=tune(rows,ids[:len(c)],pred[:len(c)],cap)
                report=check(rows[551:],[choose(s,cut) for s in pred[len(c):]])
                result[mode+'-'+str(cap)]=dict(result=report,cut=cut)
        log.append(result)
    s=summarize(log)
    print(s,flush=True)
    Path('out/decision-source.json').write_text(json.dumps(dict(log=log,summary=s),indent=1)+'\n','utf8')
if __name__=='__main__':
    main()
