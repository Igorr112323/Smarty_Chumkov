"""Privileged supervision from questions only within A. At test time: document + answer."""
from pathlib import Path
import json
import numpy as np
from sklearn.ensemble import HistGradientBoostingClassifier as HGB
from spanver.topic_focus import lexical,token_matrix,aggregate
from spanver.v7_inputs import nested_graph
from spanver.compact_claims import span
from tools.claim_study import examples,check
from tools.recovery_study import views,tune,choose,summarize
from tools.island_study import fit_model,prob

def fit_focus(rows,tokens,ids):
    x,y=[],[]
    for i in ids:
        if not rows[i].get('query_text'):
            continue
        words=set(lexical(rows[i]['query_text']))
        seq,t,_=tokens[i]
        x.extend(t)
        y.extend(int(w in words) for w in seq)
    return HGB(max_iter=45,learning_rate=.09,max_leaf_nodes=12,min_samples_leaf=30,
               l2_regularization=4,random_state=1337,early_stopping=False).fit(np.asarray(x),np.asarray(y))

def topic_features(rows,chain,tokens,test):
    ix={r['pair_id']:i for i,r in enumerate(rows)}
    a=[ix[k] for k in chain['A_fit_ids']]
    out=np.zeros((len(rows),34))
    for fold in chain['inner_OOF']+[dict(fit_gold_ids=chain['A_fit_ids'],predict_ids=[rows[j]['pair_id'] for j in test])]:
        train=[ix[k] for k in fold['fit_gold_ids']]
        target=[ix[k] for k in fold['predict_ids']]
        assert set(train).issubset(a) and set(train).isdisjoint(target)
        predictor=fit_focus(rows,tokens,train)
        probs=predictor.predict_proba(np.vstack([tokens[i][1] for i in target]))[:,1]
        start=0
        for i in target:
            end=start+len(tokens[i][0])
            out[i]=aggregate(tokens[i],probs[start:end])
            start=end
    return out,a

def main():
    rows=examples()
    tokens=[token_matrix(r['model_output'],r['document_text']) for r in rows]
    X=np.load('out/extent-design.npy',allow_pickle=False)
    y=np.load('out/extent-target.npy',allow_pickle=False)
    log=[]
    for chain in nested_graph(rows[:551])['chains']:
        k=chain['outer_fold']
        c=views(k,'c')
        v=views(k,'v')
        ids=[d['i'] for d in c+v]
        Z,A=topic_features(rows,chain,tokens,ids)
        outcomes={}
        for method,F in [('features',X),('topic',Z),('union',np.c_[X,Z])]:
            model=fit_model(F,(y==2).astype(int),A,c=.008)
            p=prob(model,F[ids])
            for merge in ('only','rescore','rescue'):
                predictions=[]
                for j,(d,b) in enumerate(zip(c+v,p)):
                    peak=float(d['p'][2])
                    ans=rows[ids[j]]['model_output']
                    spans=d['base']
                    score=d['q']
                    if merge=='only':
                        spans=[span(0,len(ans)-1,b)]
                        score=b
                    elif merge=='rescore':
                        score=.55*score+.45*b
                    else:
                        if not spans and b>=.30 and peak>.1:
                            spans=[span(0,len(ans)-1,b)]
                            score=.7*b+.3*peak
                        else:
                            score=.60*score+.4*b
                    predictions.append([(s,score) for s in spans] if d['direct'] is None else [(s,1.) for s in d['direct']])
                cut=tune(rows,ids[:len(c)],predictions[:len(c)])
                m=check(rows[551:],[choose(z,cut) for z in predictions[len(c):]])
                outcomes[method+'-'+merge]=dict(result=m,cut=cut)
        log.append(outcomes)
        print('focus fold',k,flush=True)
    summary=summarize(log)
    print(summary)
    Path('out/decision-focus.json').write_text(json.dumps(dict(log=log,summary=summary),indent=1)+'\n','utf8')
if __name__=='__main__':
    main()
