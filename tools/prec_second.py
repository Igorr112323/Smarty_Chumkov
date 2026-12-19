"""Study 20B: cross-fitted stacking, token cost, and per-fold calibration."""
import argparse,json,math,csv
from collections import defaultdict
from pathlib import Path
from tools.prec_study import context,cleanout,utility as objective,data,BASE,read,save
from tools.prec_ruf import register
from tools.prec_study import decisions,predict as predict_source
from tools.mass_meter import tally,delta,acceptable
from tools.extent_full5 import counts
from spanver.prec_policy import score
from spanver.prec_meta import utility,decode
LOCK=Path('tools/prec_second_lock.json')

def groups(mx):
    cache={}
    bags=defaultdict(list)
    for k,i,v,probs in mx:
        if k not in cache:
            cache[k]=[read(BASE/f'prec-meta-{k}-{n}.json') for n in (0,1)]
        candidates={key:score(v,probs[key]) for key in ('tydi','complete','original')}
        bags[k].append((i,v,candidates,[m[str(i)] for m in cache[k]]))
    return bags

def suggestions(rows,rule):
    return [utility(v,c[rule['head']],p[rule['nli']],rule) for _,v,c,p in rows]

def predict(bags,rule):
    result=[]
    for k,seq in bags.items():
        for (i,ctx,c,p),item in zip(seq,suggestions(seq,rule),strict=True):
            result.append((k,i,decode(ctx,item,rule,rule['cuts'][k])))
    return result

def calibration(rows,seq,items,rule,caps):
    # C-only. Sweep whole score ties as one group, count exact token FPs.
    base=[0]*11
    blocks=defaultdict(lambda:[0]*11)
    for (i,ctx,c,p),cand in zip(seq,items,strict=True):
        r=rows[i]
        a=counts(r,decode(ctx,cand,rule,10.))
        base=[x+y for x,y in zip(base,a)]
        if cand:
            addition=counts(r,decode(ctx,cand,rule,-10.))
            for m in range(11):
                blocks[cand[0]][m]+=addition[m]-a[m]
    cuts=[10.]*len(caps)
    for value,vec in sorted(blocks.items(),reverse=True):
        base=[x+y for x,y in zip(base,vec)]
        for j,cap in enumerate(caps):
            if base[4]<=cap*(base[4]+base[6]) and base[8]<=.36*(base[8]+base[10]):
                cuts[j]=value
    return cuts

def val(rows):
    c=groups(context(rows,'c'))
    valrows=context(rows,'v')
    v=groups(valrows)
    meter=tally(rows)
    base,old=meter([(k,i,z['base']) for k,seq in v.items() for i,z,_,_ in seq])
    best={}
    best_safe={}
    trace=[]
    # Each family uses identical val labels. The optional safe version restricts val token FPR to .225.
    for how in ('base','precision','direct','stack','guard','purity','school','cheap','replace','rank'):
        head='tydi' if how in ('precision','guard','cheap','replace') else 'complete'
        for nli in ((0,) if how in ('precision','base') else (0,1)):
            for cost in (0.,.07,.16,.26):
                rule=dict(how=how,head=head,nli=nli,cost=cost)
                if how=='replace':
                    thresholds=[[t]*5 for t in (.025,.06,.10,.15)]
                else:
                    caps=(.19,.235,.27,.30,.325,.345)
                    thresholds=list(zip(*(calibration(rows,c[k],suggestions(c[k],rule),rule,caps)
                                         for k in range(5))))
                props={k:suggestions(seq,rule) for k,seq in v.items()}
                for cuts in thresholds:
                    cfg=dict(rule,cuts=list(cuts))
                    runs=[(k,i,decode(z,item,cfg,cuts[k])) for k,seq in v.items()
                          for (i,z,_,_),item in zip(seq,props[k],strict=True)]
                    m,h=meter(runs)
                    name=how+'-'+str(nli)
                    ok=acceptable(m)
                    test=dict(micro=m,change=delta(base,old,m,h),config=cfg,eligible=ok)
                    trace.append(test)
                    if ok and (name not in best or objective(test)>objective(best[name])):
                        best[name]=test
                    if ok and m['token']['FPR']<=.225 and (name not in best_safe or objective(test)>objective(best_safe[name])):
                        best_safe[name]=test
        print(how,flush=True)
    if best_safe:
        name=max(best_safe,key=lambda n:objective(best_safe[n]))
        best['safe']=best_safe[name]
    if not best:
        raise ValueError('no feasible model')
    source_policy=read(Path('tools/prec_lock.json'))['plans']['original']['rule']
    for head in ('ruf','augmented'):
        forecast=predict_source(decisions(valrows,head),source_policy)
        m,h=meter(forecast)
        best[head]=dict(micro=m,change=delta(base,old,m,h),
                     config=dict(source=source_policy,head=head),eligible=acceptable(m))
    top=max((n for n in best if best[n]['eligible']),key=lambda n:objective(best[n]))
    summary=dict(baseline=base,chosen=top,plans={n:s['config'] for n,s in best.items()},validation=best)
    save(LOCK,summary)
    save(BASE/'prec-second-val.json',trace,True)
    print(top,best[top]['config'],best[top]['micro']['span'],flush=True)

def final(rows):
    plans=read(LOCK)['plans']
    mx=context(rows,'t')
    test=groups(mx)
    def apply(cfg):
        if 'source' in cfg:
            return predict_source(decisions(mx,cfg['head']),cfg['source'])
        return predict(test,cfg)
    cleanout(rows,mx,plans,apply,LOCK,'prec-second')

if __name__=='__main__':
    register()
    p=argparse.ArgumentParser()
    p.add_argument('--final',action='store_true')
    (final if p.parse_args().final else val)(data())
