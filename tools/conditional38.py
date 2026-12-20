"""Conditional and matched-pair logistic models with domain balancing.

Learn risk and scope separately. Model inputs never include labels, domain
names, source flags or hashes. Use document folds for all derived targets.
Only signed training groups can supply the auxiliary fit.
"""
from __future__ import annotations
import argparse,time,json
import numpy as np
from tools.scoreboard38 import data,REPORT,export
from tools.teaching38 import SOURCES,block
from tools.fit38 import indices
from tools.portable38 import params,FEATURES,write_model
from tools.corpus38 import get
from spanver.readout38 import apply
from spanver.fact38 import checksum

def observed(m,ids,part):
    b=m[part]
    y=b['y']
    owners=b['owner']
    p=m['head']['y'][owners]
    n=np.bincount(owners)[owners]
    valid=np.isin(owners,ids)
    any_error,whole,coverage,plural,isolated=p.T
    affirmative=any_error>0
    mixed=affirmative & (coverage<.93)
    if part=='head':
        # Targets 1,2,3,4 are only meaningful when the reply is faulty.
        t=[any_error,whole,coverage,plural,isolated]
        w=[np.ones(len(y)),affirmative,affirmative,affirmative,affirmative]
    else:
        # When more than one assertion exists, a blanket label is weak
        # evidence for *which* assertion is faulty. Keep it for coverage.
        hit,cover,local,dense,touch=y.T
        vague=affirmative & (coverage>.93) & (n>1)
        informative=(~affirmative)|mixed|(n==1)
        t=[hit,cover,hit,dense,touch]
        w=[informative,np.where(vague,.25,1.),mixed,informative,informative]
    names=b['names']
    x=b['x'][valid].astype('f8')
    group=np.asarray([r.get('domain','all')for r in m['rows']])[owners[valid]]
    weight=np.column_stack(w)[valid].astype('f8')
    if part=='unit':weight/=np.sqrt(n[valid,None])
    return dict(x=x,y=np.column_stack(t)[valid],w=weight,groups=group,ids=owners[valid],names=names)

def contrasts(sample,X,target):
    # State explicitly which unit was marked *within* a positive answer.
    # Every response contributes equal total mass regardless of claim count.
    owner=sample['ids']
    y=sample['y'][:,target]
    v=sample['w'][:,target]
    changes=np.flatnonzero(np.diff(owner))+1
    lo=np.r_[0,changes]
    hi=np.r_[changes,len(y)]
    first=[];last=[];weights=[]
    for a,b in zip(lo,hi):
        if b<=a+1:continue
        ok=v[a:b]>0
        pos=np.flatnonzero((y[a:b]>.64)&ok)+a
        neg=np.flatnonzero((y[a:b]<.15)&ok)+a
        if not len(pos)or not len(neg):continue
        for i in pos:
            for j in neg:
                first.append(i);last.append(j)
                weights.append(1./(len(pos)*len(neg)))
    if not first:return
    return X[first]-X[last],np.array(weights)

def fit(pieces,part,prior,strength,eta,power,mining,seed):
    from sklearn.linear_model import LogisticRegression
    m,n=pieces[0][1]['x'].shape
    count=sum(len(p['x'])for _,p in pieces)
    assert n and count and all(piece['names']==pieces[0][1]['names']for _,piece in pieces)
    # Scale only on fit partitions. Suppress rare, low-variance columns.
    mu=sum(w*np.mean(p['x'],axis=0)for w,p in pieces)
    sd=np.sqrt(sum(w*np.mean((p['x']-mu)**2,axis=0)for w,p in pieces))
    sd=np.maximum(sd,.07)
    scaled=[np.clip((p['x']-mu)/sd,-4,4) for w,p in pieces]
    names=pieces[0][1]['names']
    coef=[];intercept=[]
    details=[]
    for j in range(5):
        batches=[];deltas=[];info=[]
        for (mass,p),x in zip(pieces,scaled):
            y=p['y'][:,j]
            w=p['w'][:,j].copy()
            if not np.any(w>0):continue
            _,h,n=np.unique(p['groups'],return_inverse=True,return_counts=True)
            w/=np.maximum(20,n[h]).astype(float)**power
            if mining and j in (0,1,3,4):
                semantic=p['x'][:,names.index('F_semantic')]
                guard=p['x'][:,names.index('F_guard')]
                hard=(((semantic+guard)>1.23)&(y<.1))|(((semantic+guard)<.68)&(y>.8))
                w[hard]*=1.48
            rate=np.average(y,weights=w)
            # Smooth per-source class rates toward a common prior.
            pos=w*y
            neg=w*(1.-y)
            if .00001<rate<.99999:
                target=prior if j==0 or part=='unit' else (rate+.5)*.5
                pos*=target/rate
                neg*=(1.-target)/(1.-rate)
            weight=np.concatenate((pos,neg))
            weight*=mass/weight.sum()
            b=np.where(weight>0)[0]
            labels=(b<len(y)).astype(int)
            batches.append((x[b%len(y)],labels,weight[b]))
            info.append([int((w>0).sum()),float(rate),float(np.average(labels,weights=weight[b]))])
            if part=='unit' and eta>0. and j in (0,2,3,4):
                pair=contrasts(p,x,j)
                if pair is not None:
                    dx,dw=pair
                    dw*=mass/dw.sum()
                    deltas.append((np.concatenate((dx,-dx)),np.repeat([1,0],len(dx)),np.tile(dw*.5,2)))
        if not batches:
            coef.append(np.zeros_like(mu).tolist());intercept.append(0.);details.append([]);continue
        X,y,w=map(np.concatenate,zip(*batches))
        # Intercept is fitted on regular observations only. Use a user
        # column for the offset so matched comparisons have zero offset.
        base=np.column_stack((X,np.full(len(y),6.)))
        w/=w.sum()
        pairs=0
        if deltas:
            dx,dy,dw=map(np.concatenate,zip(*deltas))
            base=np.concatenate((base,np.column_stack((dx,np.zeros(len(dy))))))
            y=np.r_[y,dy];w=np.r_[w,eta*dw/dw.sum()]
            pairs=len(dy)//2
        if len(np.unique(y))<2:
            beta=np.zeros(base.shape[1])
            beta[-1]=4. if y[0] else -4.
        else:
            obj=LogisticRegression(C=strength,fit_intercept=False,solver='lbfgs',max_iter=220,tol=2.e-7,random_state=seed+j)
            beta=obj.fit(base,y,sample_weight=w).coef_[0]
        coef.append(beta[:-1].tolist());intercept.append(float(beta[-1])*6.)
        details.append(dict(inputs=info,matched=pairs))
    model=dict(kind='logit',coef=coef,intercept=intercept,mu=mu.tolist(),sd=sd.tolist())
    return dict(columns=names,blend=[[1.,model]]),details

def train(tag,sources=(),mass=0.,style='portable',prior=.42,strength=1.35,eta=.48,power=.42,mining=False,seed=831):
    assert 0<=mass<=1 and (sources and mass>0 or not sources and mass==0)
    assert len(set(sources))==len(sources) and set(sources)<=set(SOURCES)
    assert .1<prior<.9 and strength>0 and eta>=0
    start=time.monotonic()
    r,v,f,h=data()
    base=block('gold',r+v,style)
    extra=[block(group,get(group),style)for group in sources]
    fields=['head','unit']
    shared={s:[(mass/len(extra),observed(t,np.arange(len(t['rows'])),s))for t in extra]for s in fields}
    schedules=indices(r,v,f)if mass<1 else [('final',np.array([],dtype=int),np.arange(len(r+v)))]
    scores={};runs=[]
    full=dict(X=base['head']['x'],U=base['unit']['x'],names=base['head']['names'],unit_names=base['unit']['names'])
    for k,(name,tr,te)in enumerate(schedules):
        assert not set(tr)&set(te)
        note=dict(name=name,n_fit=len(tr),n_predict=len(te))
        model={}
        for field in fields:
            samples=shared[field][:]
            if mass<1:samples.insert(0,(1-mass,observed(base,tr,field)))
            model[field],note[field]=fit(samples,field,prior,strength,eta,power,mining,seed+35*k)
        for field,Y in zip(fields,apply(full,model)):
            key=('domain'if name in ('ruscibench','sberquad','mfava')else 'standard')+'_'+field
            if key not in scores:scores[key]=np.full(Y.shape,np.nan)
            active=np.isin(base[field]['owner'],te)
            assert not np.isfinite(scores[key][active]).any()
            scores[key][active]=Y[active]
        runs.append(note)
        print(tag,name,round(time.monotonic()-start,1),flush=True)
        if name=='final':model_sha=write_model(tag,model)
    for s in fields:
        assert np.isfinite(scores['standard_'+s]).all()
        if mass==1:scores['domain_'+s]=scores['standard_'+s].copy()
        assert np.isfinite(scores['domain_'+s][base[s]['owner']<len(r)]).all()
    target=FEATURES/(tag+'.npz')
    np.savez_compressed(target,**scores)
    export(REPORT/('export-'+tag+'.json'),dict(id=tag,runs=runs,training=sources,mass=mass,style=style,
        prior=prior,strength=strength,eta=eta,power=power,mining=mining,seed=seed,model=model_sha,
        trainer=checksum(__file__),archive=checksum(target),family='conditional',source=checksum('tools/teaching38.py')))
    for field,y in zip(fields,apply(full,params(tag))):
        hit=base[field]['owner']>=len(r)
        assert np.abs(y[hit]-scores['standard_'+field][hit]).max()<1.e-10
    print('done',tag,model_sha,round(time.monotonic()-start,1),flush=True)

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('tag')
    p.add_argument('--sources',nargs='*',choices=SOURCES,default=[])
    p.add_argument('--mass',type=float,default=0.)
    p.add_argument('--style',choices=['all','semantic','blind','base','portable'],default='portable')
    p.add_argument('--prior',type=float,default=.42)
    p.add_argument('--strength',type=float,default=1.35)
    p.add_argument('--eta',type=float,default=.48)
    p.add_argument('--power',type=float,default=.42)
    p.add_argument('--mining',action='store_true')
    p.add_argument('--seed',type=int,default=831)
    train(**vars(p.parse_args()))
