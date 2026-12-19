"""Ablations, same independent validation cases for every model. No test views."""
import json,gzip,sys
from pathlib import Path
import numpy as np
from collections import Counter
from tools.cause_fit import fit
from tools.claim_study import examples
from tools.claim_evaluate import select,counts,metrics
from tools.decision_trace import assign,coords
from spanver.cause_choose import score,decode,trap

STAGES={'risk':['head','duel','context','balanced'],'gate':['verify','prior','local','adaptive'],
        'multi':[.36,.46],'filter':['denial','crosscheck'],'support':[True],'undo':[.27,.40],
        'bounds':['join','snap','contrast','refit'],'omit':['anchor','topic','confirm','quote']}

def load_views(k,tag):
    assert tag in ('c','v')
    with gzip.open(f'out/cause-features-{k}-{tag}.gz','rt',encoding='utf8') as f:
        return {int(i):g for i,g in json.load(f).items()}

def threshold(groups,rows):
    pairs=[(g['direct'],1.) if g['direct'] is not None else (g['base'],g['q']) for g in groups.values()]
    return select(rows,list(groups),pairs,.25,.28,.35)[0]

def changes(gold,r,p):
    # Resolve multiple valid matches in the same greedy order as evaluation.
    b,a=assign(r,gold),assign(p,gold)
    fp0={coords(s) for j,s in enumerate(r) if j not in b.values()}
    fp1={coords(s) for j,s in enumerate(p) if j not in a.values()}
    return [len(set(a)-set(b)),len(set(b)-set(a)),len(fp1-fp0),len(fp0-fp1)]

def predict(groups,cut,config):
    return {i:decode(g,cut,config) for i,g in groups.items()}

def evaluate(rows,groups,pred,before):
    raw=np.zeros(11,dtype=int)
    diff=np.zeros(4,dtype=int)
    subtype=Counter()
    for i,p in pred.items():
        r=rows[i]
        g=r['spans']
        raw+=counts(r,p)
        diff+=changes(g,before[i],p)
        m=assign(p,g)
        for j,z in enumerate(g):
            name=z.get('type_src',z['type'])
            if name in ('Partial','Missing','Oversight'):
                subtype[name]+=1
                subtype[name+'_TP']+=int(j in m)
                subtype[name+'_trigger']+=int(trap(groups[i]))
    return dict(raw=raw.tolist(),delta=diff.tolist(),subtype=subtype)

def combine(records):
    def sums(name):
        return np.sum([f[name] for f in records],axis=0).tolist()
    raw=sums('raw')
    tp,fp,fn=raw[:3]
    f=np.asarray([metrics(r['raw'])['span']['F1'] for r in records])
    return dict(raw=raw,delta=sums('delta'),pooled=metrics(raw),mean=float(f.mean()),
                gap=int(np.ceil((2*tp+fp+fn)/4))-tp,more_if_no_FP=max(0,int(np.ceil((fn+fp-2*tp)/3))),
                subtype=sum((Counter(f['subtype']) for f in records),Counter()))

def run(folds,rows,cfg,prev):
    return combine([evaluate(rows,g,predict(g,t,cfg),p) for (g,t),p in zip(folds,prev,strict=True)])

def main():
    rows=examples()
    pilot='--pilot' in sys.argv
    folds=[]
    cuts=[]
    stats=[]
    for k in range(5):
        cal=load_views(k,'c')
        val=load_views(k,'v')
        assert list(val)==list(range(551,701))
        h=fit(cal,rows) if pilot else json.loads(Path(f'out/cause-heads-{k}.json').read_text('utf8'))
        stats.append(h['diagnostics'])
        for g in val.values():
            score(g,h)
        t=threshold(cal,rows)
        cuts.append(t)
        folds.append((val,t))
    cfg={}
    prev=[predict(g,t,cfg) for g,t in folds]
    base=run(folds,rows,cfg,prev)
    print('control',base['raw'],cuts,flush=True)
    log={}
    chosen=base
    for name,variants in STAGES.items():
        group={}
        for v in variants:
            candidate=dict(cfg,**{name:v})
            cur=run(folds,rows,candidate,prev)
            group[str(v)]=cur
        best=max(variants,key=lambda v:(group[str(v)]['mean'],-group[str(v)]['raw'][1]))
        trial=group[str(best)]
        m=trial['pooled']
        ok=(trial['mean']>chosen['mean'] and m['token']['FPR']<=.30 and
            m['token']['F1']>=.50 and m['answer']['F1']>=.50 and m['answer']['FPR']<=.35)
        log[name]=dict(start=chosen['raw'],best=best,keep=ok,variants=group)
        print(name,best,ok,round(trial['mean'],5),trial['raw'][:3],trial['delta'],flush=True)
        if ok:
            cfg[name]=best
            chosen=trial
            prev=[predict(g,t,cfg) for g,t in folds]
    controls=[predict(g,t,{}) for g,t in folds]
    records=[evaluate(rows,g,predict(g,t,cfg),p) for (g,t),p in zip(folds,controls)]
    result=dict(source='C calibration pilot' if pilot else 'inner A',cuts=cuts,diagnostics=stats,
                delta='TP recovered, TP lost, FP added, FP removed',base=base,steps=log,cfg=cfg,
                result=combine(records),by_model=records)
    dest='cause-pilot' if pilot else 'cause-dev'
    Path('out/'+dest+'.json').write_text(json.dumps(result,indent=1)+'\n','utf8')
if __name__=='__main__':
    main()
