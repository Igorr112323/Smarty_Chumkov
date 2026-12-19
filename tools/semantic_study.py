"""Linear transfer from frozen embeddings. No answers, labels or predictions shared between fits."""
from pathlib import Path
import json
import numpy as np
from spanver.expert_choice import dual,summary
from spanver.compact_claims import span
from spanver.v7_inputs import nested_graph
from tools.recovery_study import prepare,views,tune,choose,summarize,local_probabilities,check
from tools.island_study import train,fit_model,prob
from tools.extent_full5 import p4_iou
from tools.expert_study import overall_inputs,fit_whole,whole_prob

def make_features(rows,sem):
    src=np.load('out/semantic-gap.npz',allow_pickle=False)
    owner,x=src['owner'],src['inputs']
    items=np.array([(i,l,r) for i,parts in enumerate(sem) for l,r,z in parts])
    assert np.array_equal(owner,items) and np.isfinite(x).all()
    q=np.array([z for parts in sem for l,r,z in parts])
    global_idx=np.unique(owner[:,0],return_index=True)[1]
    s=np.asarray([summary(s) for s in sem])
    wide=x[global_idx]
    focus=x[:,-30:]-wide[owner[:,0],-30:]
    b=np.column_stack([wide[:,-30:],s])
    local=np.column_stack([x[:,-30:],s[owner[:,0]],focus,q,q-s[owner[:,0],3],
                             owner[:,1]/(1+owner[:,2])])
    y=np.array([int(any(2*(g['end']-g['start']+1)<len(rows[i]['model_output']) and
                               p4_iou((a,b),(g['start'],g['end']))>=.5 for g in rows[i]['spans']))
                for i,a,b in owner])
    return np.c_[wide,b],b,owner,np.c_[x,local],local,y,global_idx

def main():
    rows,bundle,tables,sem=prepare(True)
    X,y=overall_inputs(sem)
    wide,signal,owner,loc,short,ly,first=make_features(rows,sem)
    log=[]
    for chain in nested_graph(rows[:551])['chains']:
        k=chain['outer_fold']
        aset=set(chain['A_fit_ids'])
        a=[i for i,r in enumerate(rows[:551]) if r['pair_id'] in aset]
        models,_=train(bundle,rows,chain)
        c,v=views(k,'c'),views(k,'v')
        ids=[d['i'] for d in c+v]
        proba=local_probabilities(bundle,ids,models)
        learned=whole_prob(fit_whole(X,y,a),X[ids])
        ref=[dual(rows[i]['model_output'],tables[i],d,sem[i],z,proba[i],'repair') for i,d,z in zip(ids,c+v,learned)]
        usable=np.ones(len(owner),dtype=bool)
        usable[first]=False
        train_idx=np.flatnonzero(np.isin(owner[:,0],a)&usable)
        out={}
        for tag,f,ff,scale in [('embedding',wide,loc,.00075),('attention',signal,short,.025)]:
            global_p=prob(fit_model(f,(y==2).astype(int),a,c=scale),f[ids])
            part=fit_model(ff,ly,train_idx,c=scale)
            lp=prob(part,ff)
            for approach in ('direct','revise','extend'):
                pred=[]
                for i,d,b,item in zip(ids,c+v,global_p,ref):
                    indices=np.flatnonzero((owner[:,0]==i)&usable)
                    if d['direct'] is not None:
                        pred.append(item)
                        continue
                    a1=rows[i]['model_output']
                    peak=max(indices,key=lambda j:lp[j],default=None)
                    score=lp[peak] if peak is not None else 0.
                    if approach=='direct':
                        cur=[(span(0,len(a1)-1,b),b)]
                        if peak is not None and score>b:
                            cur=[(span(*map(int,owner[peak,1:]),score),score)]
                    elif approach=='revise':
                        cur=[]
                        for s,z in item:
                            local=s['end']+1-s['start']<len(a1)/2
                            cur.append((s,.65*z+.35*(score if local else b)))
                    else:
                        cur=item
                        if not cur and b>.4:
                            cur=[(span(0,len(a1)-1,b),b)]
                        if peak is not None and score>.23 and (not cur or score>b):
                            cur=[(span(*map(int,owner[peak,1:]),score),min(1.,score+.18))]
                    pred.append(cur)
                cut=tune(rows,ids[:len(c)],pred[:len(c)],.31)
                result=check(rows[551:],[choose(s,cut) for s in pred[len(c):]])
                out[tag+'-'+approach]=dict(cut=cut,result=result)
        log.append(out)
        print(k,flush=True)
    s=summarize(log)
    print(s)
    Path('out/decision-semantic.json').write_text(json.dumps(dict(log=log,summary=s),indent=1)+'\n','utf8')
if __name__=='__main__':
    main()
