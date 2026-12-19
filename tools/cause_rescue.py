"""Precision-oriented second pass after the first six source-specific interventions."""
import json,sys
from pathlib import Path
from spanver.cause_rescue import score,rescue
from tools.cause_dev import (examples,load_views,threshold,fit,evaluate,combine)

STAGES={'weak2':['broad','island','overtake','context'],'gate2':['ensemble','grounded','weak_answer'],
        'multi2':['split','append'],'filter2':['denial','relations'],
        'snap2':['narrow','extend','align'],'partial2':['theme','anaphora','fields']}

def experiment(folds,rows,start):
    cfg=dict(start=start)
    prev=[{i:rescue(g,t,cfg) for i,g in items.items()} for items,t in folds]
    def test(c,reference):
        res=[{i:rescue(g,t,c) for i,g in items.items()} for items,t in folds]
        rec=[evaluate(rows,g,p,r) for (g,t),p,r in zip(folds,res,reference,strict=True)]
        return combine(rec),res,rec
    base,_,_=test(cfg,prev)
    controls=[{i:rescue(g,t,{}) for i,g in items.items()} for items,t in folds]
    steps={}
    chosen=base
    for name,variants in STAGES.items():
        group={}
        for v in variants:
            group[v]=test(dict(cfg,**{name:v}),prev)[0]
        best=max(variants,key=lambda v:(group[v]['mean'],-group[v]['raw'][1]))
        trial=group[best]
        m=trial['pooled']
        ok=(trial['mean']>chosen['mean'] and m['token']['FPR']<=.30 and
            m['token']['F1']>=.50 and m['answer']['F1']>=.50 and m['answer']['FPR']<=.35)
        steps[name]=dict(start=chosen['raw'],best=best,keep=ok,variants=group)
        if ok:
            cfg[name]=best
            chosen,prev,_=test(cfg,prev)
        print(name,best,ok,round(trial['mean'],5),trial['raw'][:3],trial['delta'],flush=True)
    final,_,rec=test(cfg,controls)
    return dict(cfg=cfg,base=base,steps=steps,result=final,by_model=rec)

def main():
    rows=examples()
    pilot='--pilot' in sys.argv
    code='pilot' if pilot else 'dev'
    before=json.loads(Path('out/cause-'+code+'.json').read_text('utf8'))
    folds=[]
    for k in range(5):
        c=load_views(k,'c')
        v=load_views(k,'v')
        h=fit(c,rows) if pilot else json.loads(Path(f'out/cause-heads-{k}.json').read_text('utf8'))
        for g in v.values():
            score(g,h)
        folds.append((v,threshold(c,rows)))
    r=experiment(folds,rows,before['cfg'])
    assert r['base']['raw']==before['result']['raw']
    Path('out/cause-'+code+'-rescue.json').write_text(json.dumps(r,indent=1)+'\n','utf8')

if __name__=='__main__':
    main()
