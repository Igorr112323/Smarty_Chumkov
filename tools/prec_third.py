"""Study 20C. Train joint decisions in each C. Choose the policy on independent val."""
import argparse
from collections import defaultdict
from pathlib import Path
import numpy as np
from scipy.optimize import minimize
from spanver.claim_policy import overlap
from spanver.prec_joint import state,proposals,ranking,decode
from tools.prec_study import context,cleanout,utility,data,BASE,read,save
from tools.prec_ruf import register
from tools.mass_meter import tally,delta,acceptable
from tools.extent_full5 import counts
LOCK=Path('tools/prec_third_lock.json')
def prepare(rows,part):
    mx=context(rows,part)
    bags=defaultdict(list)
    for k in range(5):
        post=read(BASE/f'prec-meta-{k}-0.json')
        for f,i,z,p in mx:
            if k==f:
                bags[k].append((i,z,state(z,p,post[str(i)])))
    return bags,mx

def fit(seq,rows):
    mats=[]; offset=[]; target=[]; gid=[]
    for j,(i,ctx,b) in enumerate(seq):
        if not b:
            continue
        x,off,iou,cells,_=b
        gold=[(s['start'],s['end']) for s in rows[i]['spans']]
        good=np.array([max((overlap((u['l'],u['h']),g) for g in gold),default=0.) for u in cells])
        hits=np.where(good>=.5,good**3*np.exp(off),0.)
        target.extend(hits/max(hits.sum(),1e-8))
        mats.extend(x);offset.extend(off);gid.extend([j]*len(x))
    x=np.array(mats)
    mu=x.mean(axis=0);mu[0]=0.
    scale=np.maximum(.10,x.std(axis=0));scale[0]=1.
    x=(x-mu)/scale
    y=np.asarray(target)
    gid=np.asarray(gid)
    reg=np.full(x.shape[1],12.);reg[0]=.25
    def loss(beta):
        z=x@beta+offset
        exp=np.exp(z)
        total=1.+np.bincount(gid,weights=exp)
        grad=x.T@(exp/total[gid]-y)
        return np.log(total).sum()-y@z+.5*(beta*reg)@beta,grad+reg*beta
    r=minimize(loss,np.zeros(len(scale)),jac=True,method='L-BFGS-B')
    assert r.success
    return dict(coef=r.x.tolist(),mu=mu.tolist(),scale=scale.tolist())

def options(bags,models):
    return {k:[(i,z,proposals(b,models[k])) for i,z,b in seq] for k,seq in bags.items()}

def rank(bags,mode,price):
    return {k:[(i,z,ranking(opt,mode,price)) for i,z,opt in seq] for k,seq in bags.items()}

def predict(bags,cuts,extra):
    return [(k,i,decode(z,opt,cuts[k],extra)) for k,seq in bags.items() for i,z,opt in seq]

def calibration(rows,seq,caps):
    base=[0]*11
    events=defaultdict(lambda:[0]*11)
    for i,z,items in seq:
        old=counts(rows[i],decode(z,items,100.,None))
        base=[x+y for x,y in zip(base,old)]
        if items:
            new=counts(rows[i],[items[0][1]])
            event=events[items[0][0]]
            for j in range(11):
                event[j]+=new[j]-old[j]
    cuts=[100.]*len(caps)
    for s,a in sorted(events.items(),reverse=True):
        base=[x+y for x,y in zip(base,a)]
        for j,cap in enumerate(caps):
            if base[4]<=cap*(base[4]+base[6]) and base[8]<=.35*(base[8]+base[10]):
                cuts[j]=s
    return cuts

def val(rows):
    cs,_=prepare(rows,'c')
    vs,_=prepare(rows,'v')
    models=[fit(cs[k],rows) for k in range(5)]
    save(BASE/'prec-joint-models.json',models,True)
    train=options(cs,models);valid=options(vs,models)
    meter=tally(rows)
    base,old=meter([(k,i,z['base']) for k,seq in vs.items() for i,z,_ in seq])
    best={};log=[]
    caps=(.16,.195,.22,.25,.28,.31,.335)
    for name in ('map','medoid','mix','strict','reserve','local'):
        for cost in (0.,.09,.19,.32):
            vr=rank(valid,name,cost);cr=rank(train,name,cost)
            cuts=list(zip(*(calibration(rows,cr[k],caps) for k in range(5))))
            for j,t in enumerate(cuts):
                for extra in (None,.035):
                    key=name+('-2' if extra is not None else '')
                    m,h=meter(predict(vr,t,extra))
                    cfg=dict(mode=name,cost=cost,cap=caps[j],cuts=list(t),extra=extra)
                    entry=dict(config=cfg,micro=m,change=delta(base,old,m,h),eligible=acceptable(m))
                    log.append(entry)
                    if acceptable(m) and (key not in best or utility(entry)>utility(best[key])):
                        best[key]=entry
        print(name,flush=True)
    # Predeclare an additional conservative decision for document shift.
    pool=[z for z in log if z['eligible'] and z['micro']['token']['FPR']<=.23]
    if pool:
        best['robust']=max(pool,key=utility)
    top=max(best,key=lambda n:utility(best[n]))
    save(LOCK,dict(baseline=base,chosen=top,validation=best,plans={n:v['config'] for n,v in best.items()}))
    save(BASE/'prec-third-val.json',log,True)
    print(top,best[top]['micro']['span'],flush=True)

def final(rows):
    plans=read(LOCK)['plans']
    ts,mx=prepare(rows,'t')
    test=options(ts,read(BASE/'prec-joint-models.json'))
    def apply(cfg):
        return predict(rank(test,cfg['mode'],cfg['cost']),cfg['cuts'],cfg['extra'])
    cleanout(rows,mx,plans,apply,LOCK,'prec-third')

if __name__=='__main__':
    register()
    arg=argparse.ArgumentParser()
    arg.add_argument('--final',action='store_true')
    (final if arg.parse_args().final else val)(data())
