"""Fit base models inside A for causal mining. Nothing from C, T, val or held is used as a target."""
from pathlib import Path
import json,sys
from time import perf_counter
import numpy as np
from tools.window_data import data,isolation
from tools.claim_fit import folds
from tools.claim_bag import train
from tools.extent_full5 import fit_d1
from tools.decision_trace import caches,learner,vote,blend,decide
from spanver.v7_inputs import nested_graph,partition
from spanver.aligned_facts import align_facts

def mine(rows,tables,x,y,keys,fit,test,aux,config,cache):
    excluded=set().union(*(keys[i] for i in test))
    valid=[i for i in aux if not keys[i]&excluded]
    assert not any(keys[i]&excluded for i in fit+valid)
    print('train/aux/predict',len(fit),len(valid),len(test),flush=True)
    state,n=fit_d1([rows[i] for i in fit+valid],config,cache[0])
    print('d1',n,flush=True)
    states=[state]+train(rows,fit+valid,cache[1],config)
    probs=learner().fit(x[fit],y[fit]).predict_proba(x[test])
    output=[]
    for i,p in zip(test,probs,strict=True):
        tab=tables[i]
        a=rows[i]['model_output']
        d=rows[i]['document_text']
        g,v=vote(a,d,tab,states)
        mixed=blend(a,tab,g,v)
        base,q=decide(a,mixed,p,'balanced')
        output.append(dict(i=i,p=p.tolist(),g=g,v=v,base=base,q=q,direct=align_facts(a,d),
                      allowed=[[u['start'],u['end']] for u in mixed['rows']]))
    return output

def main():
    rows=data()
    graph=nested_graph(rows[:551])['chains']
    tables=caches(rows)
    keys=isolation(rows)
    cfg=json.loads(Path('spanver/ranker_weights.json').read_text('utf8'))
    X=np.load('out/extent-design.npy',allow_pickle=False)
    y=np.load('out/extent-target.npy',allow_pickle=False)
    start=perf_counter()
    cache=({}, {})
    for k,a,c,t,aux in folds(rows):
        if '--full' in sys.argv:
            k='full'
            a=list(range(551))
            val_keys=set().union(*keys[551:701])
            aux=[j for j in range(701,len(rows)) if not keys[j]&val_keys]
            group,_,_=partition(rows[:551],3,'cause-full')
            blocks=[{ 'predict_ids':[i for i,n in group.items() if n==m]} for m in range(3)]
        else:
            blocks=graph[k]['inner_OOF']
        for j,block in enumerate(blocks):
            dst=Path(f'out/cause-{k}-{j}.json')
            target=set(block['predict_ids'])
            test=[i for i in a if rows[i]['pair_id'] in target]
            fit=[i for i in a if i not in test]
            assert len(target)==len(test)
            if k!='full':
                assert set(rows[i]['pair_id'] for i in fit)==set(block['fit_gold_ids'])
                assert not (set(fit+test)&set(c+t))
            if dst.exists():
                assert [r['i'] for r in json.loads(dst.read_text('utf8'))]==test
                continue
            print('start',k,j,round(perf_counter()-start,1),flush=True)
            result=mine(rows,tables,X,y,keys,fit,test,aux,cfg,cache)
            tmp=dst.with_suffix('.tmp')
            tmp.write_text(json.dumps(result,separators=(',',':')),'utf8')
            tmp.replace(dst)
            print('done',k,j,round(perf_counter()-start,1),flush=True)
        if k=='full':
            break
if __name__=='__main__':
    main()
