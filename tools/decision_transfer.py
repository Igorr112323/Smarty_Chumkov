"""Measure incremental human annotation on the validation set by source cross-fitting.
In each half, only the opposite validation documents are used to augment A.
Neither a T view nor the historical trace enters this experiment.
"""
import json
from pathlib import Path
import numpy as np
from spanver.v7_inputs import nested_graph,partition,input_keys
from spanver.claim_decision import blend,decide
from spanver.decision_refine import proposals
from tools.dev_local import learner
from tools.expert_study import (train,prepare,views,check,fit_whole,whole_prob,overall_inputs,
                                local_probabilities,choose,tune,summarize)

def augmented_chain(rows,indices):
    keyed=[dict(rows[i],split='train') for i in indices]
    mapping,_,_=partition(keyed,3,'transfer-A')
    return dict(A_fit_ids=sorted(mapping),inner_OOF=[
        dict(fit_gold_ids=[p for p,f in mapping.items() if f!=j],
             predict_ids=[p for p,f in mapping.items() if f==j]) for j in range(3)])

def main():
    rows,bundle,tables,sem=prepare(True)
    X,y=overall_inputs(sem)
    xx=np.load('out/extent-design.npy',allow_pickle=False)
    yy=np.asarray([2 if any(2*(s['end']+1-s['start'])>=len(r['model_output']) for s in r['spans'])
                   else int(bool(r['spans'])) for r in rows])
    keyed=[dict(q,split='train') for q in rows[551:]]
    val_folds,_,_=partition(keyed,2,'more-human')
    keys=[input_keys(dict(r,split='train')) for r in rows]
    assert not set().union(*keys[:551]).intersection(set().union(*keys[551:]))
    log=[]
    for chain in nested_graph(rows[:551])['chains']:
        k=chain['outer_fold']
        a=[i for i,r in enumerate(rows[:551]) if r['pair_id'] in set(chain['A_fit_ids'])]
        c,v=views(k,'c'),views(k,'v')
        output={name:{} for name in ('local','full','extent','guard')}
        cuts={name:[] for name in output}
        for fold in range(2):
            extra=[d['i'] for d in v if val_folds[rows[d['i']]['pair_id']]!=fold]
            test=[d for d in v if d['i'] not in extra]
            fit=a+extra
            ids=[d['i'] for d in c+test]
            assert not set().union(*(keys[i] for i in fit)).intersection(set().union(*(keys[i] for i in ids)))
            models,_=train(bundle,rows,augmented_chain(rows,fit))
            local=local_probabilities(bundle,ids,models)
            learned=whole_prob(fit_whole(X,yy,fit),X[ids])
            enriched=learner().fit(xx[fit],yy[fit]).predict_proba(xx[ids])
            predictions={name:[] for name in output}
            for i,d,z,p in zip(ids,c+test,learned,enriched,strict=True):
                a1=rows[i]['model_output']
                table=blend(a1,tables[i],d['g'],d['v'])
                primary,q=decide(a1,table,p,'balanced')
                view=dict(d,p=p.tolist(),base=primary,q=q)
                for name in output:
                    cur=d if name=='local' else view
                    if name=='extent':
                        pr=[(s,1.) for s in d['direct']] if d['direct'] is not None else [(s,q) for s in primary]
                    else:
                        pr=proposals(a1,tables[i],cur,sem[i],z,local[i],'repair' if name=='guard' else 'independent')
                    predictions[name].append(pr)
            for name,pr in predictions.items():
                cut=max(.35,tune(rows,ids[:len(c)],pr[:len(c)],.30))
                cuts[name].append(cut)
                for i,pred in zip(ids[len(c):],pr[len(c):],strict=True):
                    assert i not in output[name]
                    output[name][i]=choose(pred,cut)
        record={}
        for name,res in output.items():
            assert sorted(res)==list(range(551,701))
            report=check(rows[551:],[res[i] for i in sorted(res)])
            record[name]=dict(cut=cuts[name],result=report)
        log.append(record)
        print(k,flush=True)
    s=summarize(log)
    print(s,flush=True)
    Path('out/decision-transfer.json').write_text(json.dumps(dict(log=log,summary=s),indent=1)+'\n','utf8')
if __name__=='__main__':
    main()
