"""Separate broad and local errors. Learn conditional location only within positive answers."""
import json
from pathlib import Path
import numpy as np
from sklearn.ensemble import HistGradientBoostingClassifier as HGB
from tools.dev_layer_study import rows_for, errors
from tools.dev_vote import sweep, utility
from tools.check_ranks import read
from spanver.module import verify
from spanver.ranker import score_candidates
from spanver.measurement import measure

def feature_arrays(records, tables):
    x,y,loc,gold,kind,offsets=[],[],[],[],[],[0]
    for row,(full,summary,items,positive) in zip(records,rows_for(records,tables),strict=True):
        length=len(row['model_output'])
        large=any((s['end']-s['start']+1)*2>=length for s in row['spans'])
        y.append(2 if large else int(positive))
        whole=list(full)+list(summary.flatten())
        if items:
            vals=np.array([v[:22] for _,v,_,_ in items])
            aggregate=np.hstack((vals.min(axis=0),vals.max(axis=0),vals.std(axis=0)))
        else:
            aggregate=np.zeros(66)
        x.append(whole+list(aggregate))
        for (a,b),v,s,hit in items:
            # Aggregate the evidence outside the candidate, avoiding overlapping neighbours.
            others=[u[:22] for (i,j),u,_,_ in items if j<a or i>b]
            delta=np.array(v[:22])-np.mean(others,axis=0) if others else np.zeros(22)
            rel=(b-a+1)/length
            loc.append(list(v)+list(delta)+list(s.flatten())+[rel])
            gold.append(hit)
            kind.append(y[-1])
        offsets.append(len(gold))
    return tuple(np.asarray(g) for g in (x,y,loc,gold,kind,offsets))

def learner():
    return HGB(max_iter=55,learning_rate=.075,l2_regularization=3,max_leaf_nodes=8,min_samples_leaf=12,
               random_state=117812,early_stopping=False)

def run():
    train=[r for r in read('train') if r['source_dataset'] in ('gold_v3','mfava_train_v3')]
    val=read('val')
    tables=[json.loads(s) for s in Path('out/layers.jsonl').read_text('utf8').splitlines()]
    assert len(tables)==len(train)+len(val)
    x,y,c,g,k,_=feature_arrays(train,tables[:len(train)])
    xv,_,cv,_,_,starts=feature_arrays(val,tables[len(train):])
    p=learner().fit(x,y).predict_proba(xv)
    local=(k==1)&(c[:,-1]<.85)
    broad=k==2
    pl=learner().fit(c[local],g[local]).predict_proba(cv)[:,1]
    pb=learner().fit(c[broad],g[broad]).predict_proba(cv)[:,1]
    print('train',np.bincount(y),flush=True)
    from spanver.protocol_candidates import candidate_spans
    proposals=[]
    for i,row in enumerate(val):
        a,d=row['model_output'],row['document_text']
        base=verify(a,d)['spans']
        scores=score_candidates(a,d)
        risks={(q['start'],q['end']):q['risk'] for q in scores['rows']}
        pool=[]
        for j,(l,r,_) in enumerate(candidate_spans(a),start=starts[i]):
            broad_prob,local_prob=pb[j]*p[i,2],pl[j]*p[i,1]
            score=broad_prob+local_prob
            current=risks.get((l,r),0)
            pool.append((dict(start=l,end=r),score,current))
        proposals.append((base,pool,scores['gate_probability']))
    out={'train_classes':np.bincount(y).tolist(),'experiments':{}}
    for a in (0,.25,.5,.75,1.0):
        pred=[]
        values=[]
        for i,(base,pool,gate) in enumerate(proposals):
            target=max(pool,key=lambda q:q[1]*(1-a)+q[2]*a,default=(None,0,0))
            pred.append(target[0])
            values.append([1-p[i,0],target[1]*(1-a)+target[2]*a,gate])
        u,v,z=np.array(values).T
        for name,flag in [('answer',u),('combined',np.sqrt(u*v)),('product',np.sqrt(u*z)),
                          ('confirmed',u*np.array([bool(x[0]) for x in proposals]))]:
            key=name+str(a)
            result=sweep(val,pred,flag)
            out['experiments'][key]=result
            r=result['selected']['span']
            print(key,result['threshold_percent'],r['tp'],r['fp'],round(r['f1'] or 0,4),flush=True)
    own=[base[0] if base else None for base,pool,gate in proposals]
    for name,flag in [('shipped_answer',u),('shipped_gate',z),('shipped_product',np.sqrt(u*z))]:
        out['experiments'][name]=sweep(val,own,flag)
    best=max(out['experiments'].items(),key=lambda it:utility(it[1]['selected']))
    print(best[0],best[1]['selected'],flush=True)
    Path('out/local.json').write_text(json.dumps(out,separators=(',',':'))+'\n','utf8',newline='\n')

if __name__=='__main__':
    run()
