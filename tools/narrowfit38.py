"""Estimate conditional benefit of replacing a flag with a natural sub-clause."""
from __future__ import annotations
import argparse,json,time,zlib
import numpy as np
from tools import layout38
from tools.scoreboard38 import data,REPORT,export
from tools.corpus38 import get
from tools.fit38 import indices
from tools.regionfit38 import model_factory
from tools.portable38 import FEATURES,write_model
from tools.teaching38 import SOURCES
from tools.worlds38 import raw
from tools.encode38 import load
from spanver.fact38 import checksum
from spanver.narrow38 import design
from spanver.readout38 import predict

def features(name,rows,language):
    matrix=layout38.load(name,rows)
    if language:m,z=raw(name,rows)
    else:m,z=load(name,[] if name!='gold' else ['top-224n'],rows),None
    D,K,Y=(matrix[k]for k in ('D','K','Y'))
    p,c,x=design(m,z,matrix['L'],D,K,matrix['names'],language)
    # Win and loss are separate rather than treating every neutral window
    # as a negative example. The remaining columns are bounded changes.
    a,b=Y[p],Y[c]
    y=np.column_stack([np.maximum(0.,b[:,0]-a[:,0]),np.maximum(0.,a[:,0]-b[:,0]),
        .5+.5*(b[:,1]-a[:,1]),.5+.5*(b[:,3]-a[:,3]),.5+.5*(b[:,4]-a[:,4])])
    ready=(a[:,2]>0)&((a[:,0]>.5)|(a[:,1]>.01))
    return dict(x=x,y=y,p=p,c=c,D=D,K=K,owner=K[p],ready=ready,rows=rows,exact=a[:,4]>.5,
        blanket=np.array([len(r['spans'])==1 and r['spans'][0]['start']==0 and r['spans'][0]['end']==len(r['model_output'])-1 for r in rows]))

def sample(t,idx,mass,mode):
    i=t['owner'];p=t['p']
    mask=t['ready']&np.isin(i,idx)
    w=np.bincount(p)[p].astype('f8')**(-.75)
    total=np.bincount(i,weights=w*mask)
    w/=np.maximum(1.,total[i])
    w[t['exact']]*=1.18
    if mode=='fragment':w[t['blanket'][i]]*=.30
    if mode=='cautious':w[t['blanket'][i]]*=1.75
    if mode=='specific':w[t['y'][:,0]>.5]*=2.0
    assert mask.any()
    return t['x'][mask],t['y'][mask],w[mask]*(mass/w[mask].sum())

def fit(tag,sources,mass,lexical,mode,family):
    assert bool(sources)==(mass>0)and 0<=mass<=1
    language=not lexical
    start=time.monotonic()
    r,v,f,h=data()
    t=features('gold',r+v,language)
    fixed=[]
    for key in sources:
        m=features(key,get(key),language)
        fixed.append(sample(m,np.arange(len(m['rows'])),mass/len(sources),mode))
    print(tag,t['x'].shape,[a[0].shape for a in fixed],flush=True)
    schedules=indices(r,v,f)if mass<1 else [('final',[],np.arange(len(r+v)))]
    out={};runs=[]
    for j,(name,tr,te)in enumerate(schedules):
        assert set(tr).isdisjoint(te)
        batch=fixed[:]
        if mass<1:batch.insert(0,sample(t,tr,1.-mass,mode))
        x,y,w=[np.concatenate(a)for a in zip(*batch)]
        assert abs(w.sum()-1.)<1e-6 and np.isfinite(x).all()and np.isfinite(y).all()
        estimator,model=model_factory(family,1193+31*j,x,y,w)
        k='domain'if name in ('ruscibench','sberquad','mfava')else 'standard'
        if k not in out:out[k]=np.full(t['y'].shape,np.nan)
        test=np.isin(t['owner'],te)
        assert np.isnan(out[k][test]).all()
        out[k][test]=np.clip(estimator(t['x'][test]),0.,1.)
        runs.append(dict(fold=name,n=len(tr),pairs=len(y),gain=int(y[:,0].sum()),loss=int(y[:,1].sum())))
        print(tag,name,len(y),round(time.monotonic()-start,2),flush=True)
        if name=='final':
            model_sha=write_model('region-'+tag,dict(language=language,model=model))
            actual=json.loads(zlib.decompress((FEATURES/('region-'+tag+'.z')).read_bytes()))
            residual=float(np.abs(predict(actual['model'],t['x'][test])-out[k][test]).max())
            assert residual<1e-8,residual
    if mass==1:out['domain']=out['standard'].copy()
    assert np.isfinite(out['standard']).all()and np.isfinite(out['domain'][t['owner']<len(r)]).all()
    file=FEATURES/('region-'+tag+'.npz')
    np.savez_compressed(file,p=t['p'],c=t['c'],**out)
    record=dict(tag=tag,method='nested',language=language,mode=mode,family=family,sources=sources,mass=mass,
        runs=runs,model=model_sha,predictions=checksum(file),max_abs_error=residual,
        trainer=checksum(__file__),features=checksum('spanver/narrow38.py'))
    print('done',tag,export(REPORT/('region-'+tag+'-fit.json'),record),round(time.monotonic()-start,2),flush=True)

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('tag')
    p.add_argument('--sources',nargs='*',choices=SOURCES,default=[])
    p.add_argument('--mass',type=float,default=0.)
    p.add_argument('--lexical',action='store_true')
    p.add_argument('--mode',choices=['balanced','fragment','specific','cautious'],default='balanced')
    p.add_argument('--family',choices=['extra','ridge','adaptive','wide'],default='ridge')
    fit(**vars(p.parse_args()))
