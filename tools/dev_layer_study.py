"""Compare token channels at fixed document positions. Development splits only."""
import json
from pathlib import Path
import numpy as np
from sklearn.ensemble import HistGradientBoostingClassifier
from tools.check_ranks import read, diagnostic
from tools.dev_rank_study import features
from spanver.measurement import check, hit, measure, match
from spanver.ranker import score_candidates
from spanver.module import verify

def block(a,l,r):
    arr=a[(a[:,0]<=r)&(a[:,1]>l),2:]
    if len(arr)==0:
        return np.zeros((10,4))
    return np.stack([arr.mean(axis=0),arr.std(axis=0),arr.min(axis=0),arr.max(axis=0)],axis=1)

def rows_for(records,token_tables):
    feats=[]
    for row,table in zip(records,token_tables,strict=True):
        a=row['model_output']
        matrix=np.array(table,dtype=float).reshape(-1,12)
        full,items=features(row)
        summary=block(matrix,0,len(a)-1)
        gold=check(row['spans'],a)
        sub=[]
        for (l,r),vec,_ in items:
            inside=block(matrix,l,r)
            channels=np.hstack((inside,summary,inside-summary))
            sub.append(((l,r),vec,channels,any(hit((l,r),g) for g in gold)))
        feats.append((full,summary,sub,bool(gold)))
    return feats

def fit(train,val,cols):
    def design(data):
        whole,cls,local,hit=[],[],[],[]
        weights=[]
        for fv,s,items,positive in data:
            whole.append(list(fv)+list(s[cols].flatten()))
            cls.append(positive)
            for pt,v,c,y in items:
                local.append(list(v)+list(c[cols].flatten()))
                hit.append(y)
                weights.append(1/np.sqrt(len(items)))
        return whole,cls,local,hit,np.array(weights)
    def clf():
        return HistGradientBoostingClassifier(max_iter=65,max_leaf_nodes=10,l2_regularization=2,
            learning_rate=.07,random_state=117812,early_stopping=False)
    x,y,z,h,w=design(train)
    pv,_,cv,_,_=design(val)
    p=clf().fit(x,y).predict_proba(pv)[:,1]
    c=clf().fit(z,h,sample_weight=w).predict_proba(cv)[:,1]
    return p,c

def errors(rows,preds):
    d=dict(missed_answer=0,wrong_boundary=0,extra_alarm_clean=0,extra_on_positive=0,
           short_gold=0,short_missed=0,long_gold=0,long_missed=0)
    for row,pred in zip(rows,preds,strict=True):
        a=row['model_output']
        g=check(row['spans'],a)
        m=match(check(pred,a),g)
        d['wrong_boundary' if pred else 'missed_answer']+=len(g)-len(m)
        d['extra_on_positive' if g else 'extra_alarm_clean']+=len(pred)-len(m)
        for j,(l,r) in enumerate(g):
            key='short' if 2*(r-l+1)<len(a) else 'long'
            d[key+'_gold']+=1
            d[key+'_missed']+=int(j not in m.values())
    return d

def experiment(rows,val,p,c,baseline,raw_scores,alpha):
    rankings=[]
    risk=[]
    idx=0
    for i,(fv,summary,items,_) in enumerate(val):
        options=[]
        for pt,v,channels,y in items:
            score=(1-alpha)*c[idx]+alpha*raw_scores[i].get(pt,0)
            options.append((score,pt))
            idx+=1
        options.sort(key=lambda x:-x[0])
        rankings.append([pt for _,pt in options])
        peak=options[0][0] if options else 0
        risk.append((p[i]*peak)**.5)
    summary={'ranks':diagnostic(rows,rankings),'results':{}}
    for t in [.2,.25,.3,.35,.4,.45,.5,.55,'shipped_gate']:
        flags=[bool(pred) for pred in baseline] if t=='shipped_gate' else [x>=t for x in risk]
        pred=[[dict(start=l,end=r) for l,r in rank[:1]] if flag else [] for flag,rank in zip(flags,rankings)]
        summary['results'][str(t)]=measure(rows,pred)
    def objective(item):
        t,z=item
        return min(z[k]['f1'] or 0 for k in ('span','token','answer'))-max(0,max(z[k]['fpr'] or 0 for k in ('candidate','token','answer'))-.35)
    t,selected=max(summary['results'].items(),key=objective)
    summary['chosen']=t
    print(t,[selected['span'][k] for k in ('tp','fp','fn')],round(selected['span']['f1'] or 0,4),flush=True)
    return summary

def main():
    train=[r for r in read('train') if r['source_dataset'] in ('gold_v3','mfava_train_v3')]
    val=read('val')
    tables=[json.loads(s) for s in Path('out/layers.jsonl').read_text('utf8').splitlines()]
    allfeatures=rows_for(train+val,tables)
    tr,dev=allfeatures[:len(train)],allfeatures[len(train):]
    baseline=[verify(r['model_output'],r['document_text'])['spans'] for r in val]
    raw=[{(x['start'],x['end']):x['risk'] for x in score_candidates(r['model_output'],r['document_text'])['rows']} for r in val]
    results={'baseline_errors':errors(val,baseline),'experiments':{}}
    print(results['baseline_errors'],flush=True)
    configs={'lexical':[8,9], 'first':[0,1,2,8,9], 'last':[4,5,6,8,9], 'shift':[3,7,8,9],
             'combined':list(range(10))}
    for name,cols in configs.items():
        p,c=fit(tr,dev,cols)
        for alpha in (0,.5):
            key=f'{name}:{alpha}'
            print(key,end=' ',flush=True)
            results['experiments'][key]=experiment(val,dev,p,c,baseline,raw,alpha)
        Path('out/contrast-results.json').write_text(json.dumps(results,indent=1)+'\n','utf8',newline='\n')

if __name__=='__main__':
    main()
