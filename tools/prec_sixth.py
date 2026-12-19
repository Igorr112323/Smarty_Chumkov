"""Last ablations. Same decisions as controls, and independent recalibration on C/val."""
import argparse
from pathlib import Path
from tools.prec_study import context,cleanout,utility as objective,data,BASE,read,save,decisions,predict
from tools.prec_long import register
from tools.prec_second import predict as metapredict,calibration,suggestions,decode
from tools.mass_meter import tally,delta,acceptable
from spanver.prec_policy import score

LOCK=Path('tools/prec_sixth_lock.json')
HEADS=('long','both','combined')

def bags(mx):
    groups={}
    for k in range(5):
        post=read(BASE/f'prec-meta-{k}-0.json')
        groups[k]=[(i,z,{n:score(z,p[n]) for n in HEADS},[post[str(i)]]) for f,i,z,p in mx if f==k]
    return groups

def val(rows):
    c=bags(context(rows,'c'))
    mx=context(rows,'v')
    v=bags(mx)
    meter=tally(rows)
    base,old=meter([(k,i,z['base']) for k,i,z,_ in mx])
    tests=[];best={}
    def add(name,model,run,keep=False):
        m,h=meter(run)
        r=dict(config=model,micro=m,eligible=acceptable(m),change=delta(base,old,m,h))
        tests.append(r)
        if keep or (acceptable(m) and (name not in best or objective(r)>objective(best[name]))):
            best[name]=r
    prior=read(Path('tools/prec_lock.json'))['plans']
    second=read(Path('tools/prec_second_lock.json'))['plans']
    for n in HEADS:
        for source,key in [('original',n),('rerank','rerank-'+n),('precision','vote-'+n)]:
            rule=prior[source]['rule']
            add(key,dict(head=n,rule=rule),predict(decisions(mx,n),rule),True)
        cfg=dict(second['cheap-0'],head=n)
        add('cost-'+n,cfg,metapredict(v,cfg),True)
    for n in HEADS:
        for how in ('cheap','precision','stack','school'):
            for cost in (.035,.12,.21,.30):
                cfg=dict(how=how,head=n,nli=0,cost=cost)
                props={k:suggestions(seq,cfg) for k,seq in v.items()}
                caps=(.21,.24,.27,.295,.315,.34)
                cuts=zip(*(calibration(rows,c[k],suggestions(c[k],cfg),cfg,caps) for k in range(5)))
                for ts in cuts:
                    run=[(k,i,decode(z,item,cfg,ts[k])) for k,seq in v.items()
                         for (i,z,_,_),item in zip(seq,props[k],strict=True)]
                    add('adaptive-'+how,dict(cfg,cuts=list(ts)),run)
        print(n,flush=True)
    pool=[z for z in tests if z['eligible'] and z['micro']['token']['FPR']<=.225]
    if pool:
        best['robust']=max(pool,key=objective)
    top=max((n for n in best if best[n]['eligible']),key=lambda n:objective(best[n]))
    save(LOCK,dict(baseline=base,chosen=top,validation=best,plans={n:v['config'] for n,v in best.items()}))
    save(BASE/'prec-sixth-val.json',tests,True)
    print(top,best[top]['micro']['span'],flush=True)

def final(rows):
    plans=read(LOCK)['plans']
    mx=context(rows,'t')
    test=bags(mx)
    def apply(cfg):
        if 'rule' in cfg:
            return predict(decisions(mx,cfg['head']),cfg['rule'])
        return metapredict(test,cfg)
    cleanout(rows,mx,plans,apply,LOCK,'prec-sixth')

if __name__=='__main__':
    register()
    arg=argparse.ArgumentParser()
    arg.add_argument('--final',action='store_true')
    (final if arg.parse_args().final else val)(data())
