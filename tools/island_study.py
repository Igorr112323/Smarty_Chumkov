"""Mine missed local claims with three document-isolated inner splits on A.
Outer T data and the stored trace never enter fitting, thresholding or dev results."""
from pathlib import Path
import json,sys
import numpy as np
from sklearn.preprocessing import StandardScaler
from sklearn.linear_model import LogisticRegression as LR
from spanver.island_rank import local_vectors,choices,merge
from spanver.v7_inputs import nested_graph
from tools.extent_full5 import p4_iou
from tools.claim_study import examples,check
from tools.decision_bench import scores

def inputs(rows,semantic):
    if semantic:
        sem=scores(rows[:551],'train')+scores(rows[551:],'val')
    else:
        sem=[None]*len(rows)
    x,y,B,O=[],[],[],[]
    with Path('out/windows.jsonl').open(encoding='utf8') as windows,Path('out/layers.jsonl').open(encoding='utf8') as layers:
        for i,r in enumerate(rows):
            pid,g,items=json.loads(next(windows))
            assert pid==r['pair_id']
            a=r['model_output']
            for bounds,vector in local_vectors(a,g,items,json.loads(next(layers)),sem[i]):
                x.append(vector)
                B.append(bounds)
                O.append(i)
                y.append(int(any(2*(s['end']-s['start']+1)<len(a) and p4_iou(bounds,(s['start'],s['end']))>=.5 for s in r['spans'])))
    return np.asarray(x,dtype=float),np.asarray(y),B,np.asarray(O)

def fit_model(x,y,ids,weights=None,c=.012):
    scale=StandardScaler().fit(x[ids])
    model=LR(C=c,max_iter=500,solver='lbfgs').fit(scale.transform(x[ids]),y[ids],sample_weight=weights)
    return scale,model

def prob(model,x):
    return model[1].predict_proba(model[0].transform(x))[:,1]

def train(bundle,rows,chain):
    x,y,B,O=bundle
    index={r['pair_id']:i for i,r in enumerate(rows)}
    def allowed(ids):
        return np.flatnonzero(np.isin(O,[index[i] for i in ids]))
    a=allowed(chain['A_fit_ids'])
    arows=np.unique(O[a])
    out=np.full(len(x),np.nan)
    for block in chain['inner_OOF']:
        small=allowed(block['fit_gold_ids'])
        unseen=allowed(block['predict_ids'])
        assert set(small).isdisjoint(unseen)
        out[unseen]=prob(fit_model(x,y,small),x[unseen])
    assert np.isfinite(out[a]).all() and np.isfinite(out).sum()==len(a)
    weights=np.ones(len(y))
    differences=[]
    diagnostics=dict(train_candidates=len(a),positive_candidates=int(y[a].sum()),missed=0,hard_competitors=0)
    for i in arows:
        ids=np.flatnonzero(O==i)
        pos=ids[y[ids]==1]
        neg=ids[y[ids]==0]
        if not len(pos):
            continue
        for j in pos:
            hard=[u for u in sorted(neg,key=lambda u:-out[u]) if out[u]>=out[j]]
            if hard or out[j]<.16:
                weights[j]=3.
                diagnostics['missed']+=1
            else:
                weights[j]=1.45
            for u in hard[:2]:
                weights[u]=max(weights[u],2.)
                diagnostics['hard_competitors']+=1
            for u in sorted(neg,key=lambda u:-out[u])[:4]:
                differences.append(x[j]-x[u])
    base=fit_model(x,y,a)
    hard=fit_model(x,y,a,weights[a])
    dif=np.asarray(differences)
    rank=fit_model(np.vstack((dif,-dif)),np.repeat([1,0],len(dif)),np.arange(2*len(dif)),c=.005)
    return (base,hard,rank),diagnostics

def local_prob(models,x):
    a=prob(models[0],x)
    b=prob(models[1],x)
    rank=prob(models[2],x-x.mean(axis=0))
    return [a,b,b*(.50+rank)]

def run(sem=False):
    rows=examples()
    bundle=inputs(rows,sem)
    x,y,B,O=bundle
    log={}
    for chain in nested_graph(rows[:551])['chains']:
        k=chain['outer_fold']
        models,diag=train(bundle,rows,chain)
        ds={j:json.loads(Path(f'out/dec-{k}-{j}.json').read_text('utf8')) for j in ('c','v')}
        from tools.claim_evaluate import select
        def direct(d):
            return (d['direct'],1.) if d['direct'] is not None else (d['base'],d['q'])
        cut,_=select(rows,[s['i'] for s in ds['c']],list(map(direct,ds['c'])),.25,.28,.35)
        outputs={}
        for d in ds['v']:
            i=d['i']
            s,q=direct(d)
            frozen=s if q>=cut else []
            outputs.setdefault('locked',[]).append(frozen)
            ids=np.flatnonzero(O==i)
            pp=local_prob(models,x[ids]) if len(ids) else [[],[],[]]
            for idx,kind in enumerate(('local','hard','pair')):
                candidates=[(B[u],v) for u,v in zip(ids,pp[idx])]
                for threshold in (.13,.23,.34):
                    for n in (1,3):
                        extra=choices(candidates,threshold,n)
                        prefer=d['p'][1]>d['p'][2] and d['direct'] is None
                        final=merge(frozen,extra,prefer) if d['direct'] is None else frozen
                        outputs.setdefault(f'{kind}-{threshold}-{n}',[]).append(final)
        log[k]=dict(diag=diag,results={n:check(rows[551:],p) for n,p in outputs.items()})
        print('fold',k,diag,flush=True)
    summary={}
    for n in log[0]['results']:
        ms=[fold['results'][n] for fold in log.values()]
        summary[n]=[round(float(np.mean([m['span']['F1'] for m in ms])),5),
                     round(float(np.mean([m['token']['FPR'] for m in ms])),5),
                     *[sum(m['span'][j] for m in ms) for j in ('TP','FP','FN')]]
    for method in ('locked','local','hard','pair'):
        print(method,max((v,n) for n,v in summary.items() if n.startswith(method)))
    Path('out/island-'+str(int(sem))+'.json').write_text(json.dumps(dict(log=log,summary=summary),indent=1)+'\n','utf8')
if __name__=='__main__':
    run('--semantic' in sys.argv)
