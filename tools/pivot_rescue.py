"""Fit hard-positive and ordinary calibration heads fold by fold. T labels are never features."""
import sys
from tools.pivot_lab import view,pair,finish,freeze,evaluate,best,utility,path
from tools.pivot_fit import fit
from tools.pivot_prepare import dump,cache,read
from tools.swap_curve import steps
from spanver.pivot_rescue import feature,fact_slot,restoration,final
from spanver.pivot_local import segment,choose
from pathlib import Path

def points(tag,bags):
    return [feature(p,x,parts,s) for (k,i,p,x,parts),s in zip(bags,cache('scores-'+tag)['extra'],strict=True)]
def train(m,bags,features):
    heads=[]
    for fold in range(5):
        seq=[]
        for j,(k,i,p,x,parts) in enumerate(bags):
            if k!=fold or not features[j]:continue
            hit=m.one(i,(tuple(p['chosen']),))[0][0]
            seq.append((features[j],hit,p))
        models={}
        for view_ in ('old','learn','rich','weak'):
            for mode in ('standard','contrast','missed'):
                X=[];y=[];weight=[]
                for point,hit,p in seq:
                    if mode=='missed' and p['base']: continue
                    err=bool(hit)!=bool(p['base'])
                    w=1.+(2.25 if mode=='contrast' and err else 0.)
                    X.append(point[view_]);y.append(hit);weight.append(w)
                prior=sum(v*w for v,w in zip(y,weight))/sum(weight)
                models[view_+'-'+mode]=dict(view=view_,prior=prior,head=fit(X,y,weight))
        heads.append(models)
    return heads
def run(outer):
    mp=Path('tools/pivot_rescue_heads.json')
    if not outer:
        meter,cb=view('c');cf=points('c',cb)
        models=train(meter,cb,cf)
        dump(mp,models)
    else:models=read(mp)
    tag='t' if outer else 'v'
    m,bags=view(tag);ref=pair(m,bags,outer)
    feats=points(tag,bags)
    rule=read(path('local'))['plans']['overall']['cfg']
    edges={}
    slots=[]
    for k,i,p,x,parts in bags:
        q=dict(p,base=[p['chosen']]) if p['active'] else p
        edges.setdefault('base',[]).append(q['base'])
        edges.setdefault('val',[]).append(choose(segment(parts,q,rule['mode']),q,rule))
        slots.append(fact_slot(parts))
    def values(mode):
        return [restoration(b[2],f,models[b[0]],mode) for b,f in zip(bags,feats)]
    def apply(cfg):
        scores=values(cfg['mode'])
        return [final(b[2],e,z,cfg['cuts'][b[0]],s if cfg['force'] else None)
            for b,e,z,s in zip(bags,edges[cfg['where']],scores,slots)]
    if outer:return finish('rescue',m,bags,ref,apply)
    plans={}
    fold_ids=[[j for j,b in enumerate(cb) if b[0]==k] for k in range(5)]
    controls=[[cb[j] for j in seq] for seq in fold_ids]
    refs=[meter.measure(seq,[b[2]['base'] for b in seq])[0] for seq in controls]
    for kind in models[0]:
        for rate in (.35,.75,1.35,2.25):
            mode=(kind,rate)
            cs=[restoration(b[2],f,models[b[0]],mode) for b,f in zip(cb,cf)]
            tables=[list(steps(meter,[(*b,list(map(tuple,b[2]['base']))) for b in seq],[None if cs[j] is None else (cs[j],tuple(cb[j][2]['chosen'])) for j in ix])) for ix,seq in zip(fold_ids,controls)]
            for cap in ('same','fp','zero','tight','free'):
                cuts=[]
                for table,r in zip(tables,refs):
                    pool=[t for t,w in table if w['token_fpr']<=.35 and w['answer_fpr']<=.4 and
                          (cap!='same' or w['P']<=r['P']) and (cap!='fp' or w['raw'][1]<=r['raw'][1]) and
                          (cap!='tight' or w['P']<=r['P']*.90)]
                    cuts.append(0. if cap=='zero' else (pool[-1] if pool else 10.))
                for where in edges:
                    cfg=dict(mode=mode,cuts=cuts,where=where,force=False,cap=cap)
                    d=evaluate(m,bags,ref,apply(cfg))
                    if d['valid']:
                        keys=['overall',kind,cap,where]
                        if d['strict']:keys.append('strict')
                        if d['P']==ref[0]['P']:keys.append('count')
                        if d['token']>=.525 and d['strict']:keys.append('safe')
                        best(plans,keys,d,cfg)
    for kind in models[0]:
        cfg=dict(mode=(kind,.75),cuts=[0.]*5,where='base',force=False,cap='zero')
        plans['fixed-'+kind]=dict(evaluate(m,bags,ref,apply(cfg)),cfg=cfg)
    for parent in ['overall','strict','safe','val']:
        if parent in plans:
            cfg=dict(plans[parent]['cfg'],force=True)
            plans['facts-'+parent]=dict(evaluate(m,bags,ref,apply(cfg)),cfg=cfg)
    cfg=dict(mode=('old-standard',0.),where='base',cuts=[0.]*5,force=True,cap='zero')
    plans['facts-base']=dict(evaluate(m,bags,ref,apply(cfg)),cfg=cfg)
    freeze('rescue',ref,plans,'strict' if 'strict' in plans else 'overall')
if __name__=='__main__':run('--final' in sys.argv)
