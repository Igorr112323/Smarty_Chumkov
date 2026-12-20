"""Multi-view ridge probes, using training folds only.

A block receives one share of the penalty, independently of its width.
Optional within-document contrasts suppress shifts in the topic baseline.
Store numeric coefficients on the original columns, never training vectors.
"""
from __future__ import annotations
import argparse,json,math,time
from collections import defaultdict
import numpy as np
from tools.scoreboard38 import ROOT,REPORT,data,export
from tools.teaching38 import meaningful
from tools.portable38 import FEATURES,write_model
from tools.fit38 import indices,targets
from tools.worlds38 import raw
from tools.corpus38 import get
from spanver.explain38 import new_columns
from spanver.readout38 import predict,apply
from spanver.fact38 import checksum
from spanver.probe38 import expand

SOURCES=('parallel','paraphrase','diverse','rewrite','manual')
BLOCKS=('states','difference','mid','last','align','contrast','facts','lexical','style','scores')

def group_for(name):
    if name[0]in 'VSID'and name[1:].isdigit():
        if name.startswith('V'):return ('difference','mid','last')[int(name[1:])//768]
        if name.startswith('S'):return 'scores'if int(name[1:])>=213 else'align'
        return 'contrast'
    if meaningful(name,'portable'):
        if name.startswith('F_'):return 'facts'
        if 'top_'in name and 'top_count'not in name:return 'scores'
        return 'lexical'
    return 'style'

def read(name,rows,blocks):
    m,z=raw(name,rows)
    x=new_columns(m,z)
    if any(k in blocks for k in ('difference','mid','last','align','contrast','states')):
        from tools.senses38 import get as senses
        x=expand(x,senses(name,rows,m))
    y,v=targets(rows,x)
    out={'rows':rows}
    for field,which,key,labels in [('head','names','X',y),('unit','unit_names','U',v)]:
        keys=list(map(str,x[which]))
        groups=defaultdict(list)
        for idx,k in enumerate(keys):
            b=group_for(k)
            if b in blocks:groups[b].append(idx)
        columns=[index for k in sorted(groups)for index in groups[k]]
        ids=np.arange(len(y))if field=='head'else m['I']
        assert len(columns)>0
        out[field]=dict(features=x[key][:,columns],target=labels,columns=[keys[i]for i in columns],owner=ids,
            scaling=np.array([1./math.sqrt(len(groups[k])*len(groups))for k in sorted(groups)for _ in groups[k]]))
    return out

def partition(batch,sel,mode,share,form,balance,hard):
    data=batch[mode]
    rows=batch['rows']
    owner=data['owner']
    valid=np.isin(owner,sel)
    labels=batch['head']['target']
    y=data['target']
    w=np.ones(len(owner))
    if mode=='unit':
        n=np.bincount(owner)[owner]
        broad=(n>1)&(labels[owner,1]>.5)&(labels[owner,2]>.9)
        w*=n**(-.47)
        if form=='isolated':valid&=~broad
        if form=='soft':w[broad]*=.18
        if form=='localized':w[broad]*=.08;w[y[:,2]>.5]*=1.5
    if balance:
        domains=[x['domain']for x in rows]
        stats=defaultdict(int)
        for i in sel:stats[domains[i]]+=1
        w*=np.array([max(stats[k],14)**(-.54)for k in domains])[owner]
    if hard and 'F_hybrid'in data['columns']:
        initial=data['features'][:,data['columns'].index('F_hybrid')]
        w[(labels[owner,0]==0)&(initial>=.56)]*=1.45
        w[(y[:,0]==1)&(initial<.43)]*=1.25
    selected=np.where(valid)[0]
    assert selected.size
    groups=defaultdict(list)
    for k,j in enumerate(owner[selected]):
        x=rows[j]
        groups[('d',x['document_text'])].append(k)
        groups[('a',x['model_output'])].append(k)
    # Retain only relative constraints between cases with differing annotations.
    Y=y[valid]
    pairs={tuple(g)for g in groups.values()if len(g)>1 and (np.ptp(Y[g],axis=0)>.3).any()}
    return data['features'][valid],Y,w[valid]*share/w[valid].sum(),sorted(pairs)

def regression(blocks,scaling,capacity,eta):
    offsets=np.cumsum([0]+[len(b[0])for b in blocks])
    x,y,w=[np.concatenate(cols,axis=0).astype('f8')for cols in zip(*(q[:3]for q in blocks))]
    assert np.isfinite(x).all()and np.isfinite(y).all() and np.isclose(w.sum(),1.)
    mu=w@x
    sd=np.sqrt(np.maximum(0,w@(x-mu)**2))
    sd[sd<1.e-6]=1.
    x=np.clip((x-mu)/sd,-4.,4.)*scaling
    center=w@x
    outcome=w@y
    a,b=x-center,y-outcome
    differences=[];responses=[];weights=[]
    times=0
    for offset,source in zip(offsets,blocks):
        for g in source[-1]:
            indices=np.asarray(g)+offset
            weights.append(w[indices])
            differences.append(a[indices]-a[indices].mean(0))
            responses.append(b[indices]-b[indices].mean(0))
            times+=1
    if eta and differences:
        a=np.concatenate([a,*differences])
        b=np.concatenate([b,*responses])
        w=np.concatenate([w,eta*np.concatenate(weights)])
    a*=np.sqrt(w[:,None]);b*=np.sqrt(w[:,None])
    if len(a)<a.shape[1]:
        gram=a@a.T
        gram.flat[::len(a)+1]+=1./capacity
        coef=a.T@np.linalg.solve(gram,b)
    else:
        gram=a.T@a
        gram.flat[::len(gram)+1]+=1./capacity
        coef=np.linalg.solve(gram,a.T@b)
    bias=outcome-center@coef
    result=dict(kind='ridge',coef=(coef*scaling[:,None]).T.tolist(),intercept=bias.tolist(),mu=mu.tolist(),sd=sd.tolist())
    return result,dict(rows=len(x),columns=x.shape[1],contrasts=times,target_means=outcome.tolist())

def train(tag,sources,mass,blocks,capacity,eta,form,balance,hard):
    assert 0<=mass<=1 and bool(sources)==(mass>0.)and len(set(sources))==len(sources)
    assert 1<=capacity<=2000 and 0.<=eta<=8.
    start=time.monotonic()
    r,v,f,h=data()
    study=dict(id=tag,training=sources,mass=mass,blocks=blocks,capacity=capacity,eta=eta,form=form,balance=balance,hard=hard,
        trainer=checksum(__file__),versions={k:checksum(k)for k in ['spanver/probe38.py','spanver/explain38.py','tools/teaching38.py']})
    if 'states'in blocks:blocks=set(blocks)|{'difference','mid','last'}
    base=read('gold',r+v,blocks)
    extra=[read(k,get(k),blocks)for k in sources]
    out={};shared={};history=[]
    for k in ('head','unit'):
        assert all(s[k]['columns']==base[k]['columns']for s in extra)
        shared[k]=[partition(t,np.arange(len(t['rows'])),k,mass/len(extra),form,balance,hard)for t in extra]
    schedule=indices(r,v,f)if mass<1 else [('final',[],np.arange(len(r)+len(v)))]
    for fold,tr,te in schedule:
        branch='domain' if fold in ('sberquad','ruscibench','mfava')else'standard'
        record=dict(name=fold,n_fit=len(tr),n_predict=len(te))
        model={}
        for k in ('head','unit'):
            pieces=list(shared[k])
            if mass<1:pieces.insert(0,partition(base,tr,k,1.-mass,form,balance,hard))
            Z=base[k]
            params,stats=regression(pieces,Z['scaling'],capacity,eta)
            key=branch+'_'+k
            if key not in out:out[key]=np.full(Z['target'].shape,np.nan)
            hits=np.isin(Z['owner'],te)
            assert set(tr).isdisjoint(te)and np.isnan(out[key][hits]).all()
            out[key][hits]=predict(params,Z['features'][hits])
            model[k]=dict(columns=Z['columns'],blend=[[1.,params]])
            record[k]=stats
        history.append(record)
        print(tag,fold,stats['rows'],stats['contrasts'],round(time.monotonic()-start,2),flush=True)
        if fold=='final':study['model']=write_model(tag,model)
    # Verification uses the serialized copy and the exact serving implementation.
    import zlib
    params=json.loads(zlib.decompress((FEATURES/(tag+'.z')).read_bytes()))
    data_for_export=dict(X=base['head']['features'],U=base['unit']['features'],names=base['head']['columns'],unit_names=base['unit']['columns'])
    delta=[]
    for k,p in zip(('head','unit'),apply(data_for_export,params)):
        if mass==1.:out['domain_'+k]=out['standard_'+k].copy()
        valid=base[k]['owner']>=len(r)
        assert np.isfinite(out['standard_'+k]).all()
        assert np.isfinite(out['domain_'+k][~valid]).all()
        delta.append(float(np.abs(p[valid]-out['standard_'+k][valid]).max()))
    assert max(delta)<1.e-10,delta
    path=FEATURES/(tag+'.npz')
    np.savez_compressed(path,**out)
    study.update(runs=history,archive=checksum(path),validation_error=delta)
    print('done',tag,export(REPORT/('export-'+tag+'.json'),study),round(time.monotonic()-start,2),flush=True)

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('tag')
    p.add_argument('--sources',choices=SOURCES,nargs='*',default=[])
    p.add_argument('--mass',type=float,default=0.)
    p.add_argument('--blocks',choices=BLOCKS,nargs='+',default=['states','align','contrast','facts','lexical','scores'])
    p.add_argument('--capacity',type=float,default=85.)
    p.add_argument('--eta',type=float,default=1.)
    p.add_argument('--form',choices=['isolated','soft','localized','universal'],default='soft')
    p.add_argument('--balance',action='store_true')
    p.add_argument('--hard',action='store_true')
    train(**vars(p.parse_args()))
