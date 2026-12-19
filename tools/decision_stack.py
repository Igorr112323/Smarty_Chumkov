"""Low-dimensional calibration combining answer risk, grounding and claim location."""
import json
from pathlib import Path
import numpy as np
from spanver.v7_inputs import nested_graph
from spanver.expert_choice import summary
from spanver.compact_claims import span
from spanver.recovery import pool
from spanver.claim_policy import overlap
from tools.recovery_study import prepare,views,tune,choose,summarize,local_probabilities,check
from tools.island_study import train,fit_model,prob
from tools.extent_full5 import p4_iou

def features(answer,table,d,sem,local):
    if d['direct'] is not None:
        return []
    gl,lo,hi,av,spread,*_=summary(sem)
    _,small,large=d['p']
    active=small+large
    opt=pool(answer,table,d)
    if not opt:
        return []
    peak=max(w for _,_,w in opt)
    full=max(opt,key=lambda u:u[1]-u[0])
    base=d['base']
    bag={bounds:v for bounds,v in local}
    def aligned(l,r):
        return max(((overlap((l,r),(a,b)),s) for a,b,s in sem[1:]),default=(0.,gl))
    items=[]
    for l,r,w in opt:
        a,b=aligned(l,r)
        if (l,r)!=full[:2] and ((l,r) not in bag or r-l+1>=len(answer)*.60):
            continue
        selected=int(any(s['start']==l and s['end']==r for s in base))
        whole=int((l,r)==full[:2])
        rank=float(bag.get((l,r),0))
        priors=[large if whole else small,active,w,peak,selected,d['q'],whole]
        support=[av if whole else b,gl,spread,0. if whole else b-av,a,rank]
        z=.27*w+.32*(large if whole else small)+.19*active+.22*(av if whole else b)
        if not whole:
            z+=.20*max(0,b-av)+.18*rank
        z+=.10*selected
        items.append(((l,r),priors+support,z))
    return items

def head(rows,records,wide):
    x,y,w=[],[],[]
    for i,items in records.items():
        for (l,r),v,z in items:
            x.append(v)
            y.append(int(any(p4_iou((l,r),(s['start'],s['end']))>=.5 for s in rows[i]['spans'])))
            w.append(1. if v[6] else .60)
    return fit_model(np.asarray(x),np.asarray(y),np.arange(len(y)),np.asarray(w),c=wide)

def select(head,records,ds,method):
    result=[]
    for d in ds:
        items=records[d['i']]
        if not items:
            result.append([(s,1.) for s in (d['direct'] or [])])
            continue
        post=prob(head,np.array([v for lr,v,z in items]))
        values=[]
        for q,((l,r),v,prior) in zip(post,items):
            score=float(q) if method=='raw' else .5*prior+.5*float(q) if method=='blend' else prior
            values.append((score,l,r))
        score,l,r=max(values)
        result.append([(span(l,r,score),score)])
    return result

def main():
    rows,bundle,tables,sem=prepare(True)
    log=[]
    for chain in nested_graph(rows[:551])['chains']:
        k=chain['outer_fold']
        models,_=train(bundle,rows,chain)
        c,v=views(k,'c'),views(k,'v')
        ids=[d['i'] for d in c+v]
        loc=local_probabilities(bundle,ids,models)
        records={i:features(rows[i]['model_output'],tables[i],d,sem[i],loc[i]) for i,d in zip(ids,c+v)}
        out={}
        for scale in (.025,.15):
            m=head(rows,{i:records[i] for i in ids[:len(c)]},scale)
            for mode in ('raw','blend','prior'):
                if mode=='prior' and scale>.03:
                    continue
                preds=select(m,records,c+v,mode)
                for rate in (.26,.31):
                    cut=tune(rows,ids[:len(c)],preds[:len(c)],rate)
                    ms=check(rows[551:],[choose(u,cut) for u in preds[len(c):]])
                    out[f'{mode}-{scale}-{rate}']=dict(result=ms,cut=cut)
        log.append(out)
        print('fold',k,flush=True)
    s=summarize(log)
    print(sorted(s.items(),key=lambda v:-v[1][0])[:3])
    Path('out/decision-stack.json').write_text(json.dumps(dict(log=log,summary=s),indent=1)+'\n','utf8')
if __name__=='__main__':
    main()
