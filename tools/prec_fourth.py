"""Study 20D. Frozen bilingual hidden states, no fine-tuning of the encoder on T."""
from pathlib import Path
import argparse,numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler
from tools.prec_study import context,cleanout,utility,data,BASE,read,save,folds
from tools.prec_fit import features as source
from tools.prec_ruf import register
from tools.mass_meter import tally,delta,acceptable
from tools.prec_second import calibration
from spanver.prec_meta import decode
from spanver.prec_vector import features,posterior,propose,score
LOCK=Path('tools/prec_fourth_lock.json')

def build(rows):
    orig=source('main')
    with np.load(BASE/'prec-latent.npz',allow_pickle=False) as qa:
        z=qa['z']
        idx=qa['idx']
    assert np.array_equal(idx,orig['idx'][orig['idx']<701])
    x=[];target=[];weights=[]
    for i,r in enumerate(rows[:701]):
        ix=np.where(idx==i)[0]
        x.extend(features(z[ix],orig['x'][ix]))
        for j in ix:
            l,h=orig['coords'][j]
            cov=sum(max(0,min(h,s['end'])-max(l,s['start'])+1) for s in r['spans'])/(h-l+1)
            target.append([orig['y'][j]>=.5,cov>=.6,bool(r['spans'])])
            weights.append(1./np.sqrt(len(ix)))
    return np.asarray(x),np.asarray(target,dtype=int),np.asarray(weights),idx,orig['x'].shape[1]

def fit(dataset,a):
    x,y,w,ix,n=dataset
    keep=np.isin(ix,a)
    scale=StandardScaler().fit(x[keep])
    div=scale.scale_
    div[n:]*=3.5
    u=(x[keep]-scale.mean_)/div
    models=[];bias=[]
    for j in range(3):
        label=y[keep,j]
        weights=w[keep]*np.where(label,2.5 if j!=2 else 1.35,1.)
        est=LogisticRegression(C=.003,max_iter=350).fit(u,label,sample_weight=weights)
        coef=est.coef_[0]/div
        models.append(coef)
        bias.append(float(est.intercept_[0]-scale.mean_@coef))
    return dict(w=np.array(models).T.tolist(),b=bias)

def prepare(rows,ds,part,models):
    mx=context(rows,part)
    bags={k:[] for k in range(5)}
    for k in range(5):
        post=read(BASE/f'prec-meta-{k}-0.json')
        for f,i,ctx,p in mx:
            if f==k:
                cand=score(ctx,p['tydi'])
                prob=posterior(ds[0][ds[3]==i],models[k])
                bags[k].append((i,ctx,cand,(post[str(i)],prob)))
    return bags,mx

def proposals(seq,cfg):
    return [propose(z,c,x[0],x[1],cfg) for i,z,c,x in seq]

def predict(bags,props,cfg):
    return [(k,i,decode(z,p,cfg,cfg['cuts'][k])) for k,seq in bags.items()
       for (i,z,c,x),p in zip(seq,props[k],strict=True)]

def val(rows,ds):
    models=[fit(ds,a) for k,a,c,t,aux in folds(rows)]
    save(BASE/'prec-vector-models.json',models,True)
    train,_=prepare(rows,ds,'c',models)
    valid,_=prepare(rows,ds,'v',models)
    meter=tally(rows)
    base,old=meter([(k,i,z['base']) for k,seq in valid.items() for i,z,_,_ in seq])
    best={};log=[]
    caps=(.17,.205,.232,.255,.28,.30,.325,.345)
    for name in ('prior','latent','product','blend','rescue','residual','gate'):
        for cost in (0.,.055,.12,.195,.275):
            rule=dict(how=name,cost=cost)
            props={k:proposals(seq,rule) for k,seq in valid.items()}
            trained=[calibration(rows,train[k],proposals(train[k],rule),rule,caps) for k in range(5)]
            for j,t in enumerate(zip(*trained)):
                cfg=dict(rule,cuts=list(t),cap=caps[j])
                m,h=meter(predict(valid,props,cfg))
                entry=dict(config=cfg,micro=m,change=delta(base,old,m,h),eligible=acceptable(m))
                log.append(entry)
                if acceptable(m) and (name not in best or utility(entry)>utility(best[name])):
                    best[name]=entry
        print(name,flush=True)
    pool=[z for z in log if z['eligible'] and z['micro']['token']['FPR']<=.225]
    if pool:
        best['robust']=max(pool,key=utility)
    top=max(best,key=lambda n:utility(best[n]))
    save(LOCK,dict(baseline=base,chosen=top,validation=best,plans={n:v['config'] for n,v in best.items()}))
    save(BASE/'prec-fourth-val.json',log,True)
    print(top,best[top]['micro']['span'],flush=True)

def final(rows,ds):
    plans=read(LOCK)['plans']
    test,mx=prepare(rows,ds,'t',read(BASE/'prec-vector-models.json'))
    def apply(cfg):
        props={k:proposals(seq,cfg) for k,seq in test.items()}
        return predict(test,props,cfg)
    cleanout(rows,mx,plans,apply,LOCK,'prec-fourth')

if __name__=='__main__':
    register()
    arg=argparse.ArgumentParser()
    arg.add_argument('--final',action='store_true')
    arg.add_argument('--release',action='store_true')
    args=arg.parse_args()
    rows=data()
    ds=build(rows)
    if args.release:
        save(Path('tools/prec-vector.json'),fit(ds,list(range(551))),True)
    else:
        (final if args.final else val)(rows,ds)
