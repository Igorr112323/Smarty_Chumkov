"""Fold-wise transfer of text-region geometry and contextual matches.

Each fit returns predictions separately for document and source exclusion.
Weights depend on training rows only. Utility is estimated per region and
not optimized on any protected score.
"""
from __future__ import annotations
import argparse,json,time
import numpy as np
from tools.regionfit38 import model_factory
from tools.scoreboard38 import data,export,REPORT
from tools.worlds38 import raw
from tools import layout38
from tools.corpus38 import get
from tools.portable38 import write_model,FEATURES
from tools.fit38 import indices,targets
from spanver.fact38 import checksum
from spanver.edges38 import design,estimate

def block(group,rows,variant,hidden):
    m,z=raw(group,rows)
    layout=layout38.load(group,rows)
    trace=None
    if hidden:
        from tools.senses38 import get as features
        activations=features(group,rows,m)
        for key in ('K','D'):assert np.array_equal(layout[key],activations[key])
        trace=activations['Regions']
    X,names=design(m,z,layout['L'],layout['D'],layout['K'],layout['names'],variant,trace)
    assert np.isfinite(X).all()
    return dict(X=X,Y=layout['Y'],I=layout['K'],D=layout['D'],names=names,answer=targets(rows,m)[0],m=m,rows=rows,
        universal=z[0]['hybrid'])

def usage(p,ids,algo):
    y=p['Y'];i=p['I'];a=p['answer']
    n=np.bincount(i)
    ypair=a[i,0]>.5
    active=np.isin(i,ids)
    hard_negative=(p['universal'][i]>.58)&~ypair
    broad=(a[i,1]>.5)&(a[i,2]>.87)
    w=np.ones(len(y))
    if algo=='localized':w[broad]*=.18;w[~ypair]*=.70
    if algo=='present':active&=ypair
    if algo=='precision':w[hard_negative]*=2.2
    if algo=='broad':w[broad]*=1.9
    if algo=='focus':w[(y[:,0]>.5)|(y[:,4]>.5)]*=2.2;w[hard_negative]*=1.35
    if algo=='contrast':
        # Equal total for the matching and nonmatching pools of a question
        # when both exist, preserving a separate pool of clean responses.
        hit=y[:,0]>.5
        k=np.bincount(i,weights=hit.astype(float),minlength=len(n))
        w*=np.sqrt(n[i]/np.maximum(1.,np.where(hit,k[i],n[i]-k[i])))
    w*=n[i]**(-.68)
    w[~active]=0
    assert w.sum()>0
    return active,w/w.sum()

def train(tag,sources,mass,variant,hidden,algorithm,family,test):
    assert not(set(test)&set(sources))
    assert bool(sources)==(mass>0.)and 0<=mass<=1
    begin=time.monotonic()
    r,v,f,h=data()
    base=block('gold',r+v,variant,hidden)
    extra=[block(g,get(g),variant,hidden)for g in sources]
    print(tag,base['X'].shape,[k['X'].shape for k in extra],flush=True)
    assert all(q['names']==base['names']for q in extra)
    fixed=[]
    for p in extra:
        mask,w=usage(p,np.arange(len(p['rows'])),algorithm)
        fixed.append([p['X'][mask],p['Y'][mask],w[mask]*mass/len(extra)])
    schedule=indices(r,v,f)if mass<1. else [('final',[],np.arange(len(r)+len(v)))]
    history=[];out={}
    for index,(name,tr,te)in enumerate(schedule):
        assert set(te).isdisjoint(tr)
        parts=fixed[:]
        if mass<1:
            mask,w=usage(base,tr,algorithm)
            parts.insert(0,[base['X'][mask],base['Y'][mask],w[mask]*(1.-mass)])
        x,y,w=[np.concatenate(cols) for cols in zip(*parts)]
        assert len(x)==len(y)==len(w)and abs(w.sum()-1.)<1e-6
        model,weights=model_factory(family,38160+index*113,x,y,w)
        mode='domain' if name in ('ruscibench','sberquad','mfava')else'standard'
        if mode not in out:out[mode]=np.full(base['Y'].shape,np.nan)
        part=np.isin(base['I'],te)
        assert np.isnan(out[mode][part]).all()
        out[mode][part]=np.clip(model(base['X'][part]),0,1)
        history.append(dict(fold=name,n_fit=len(tr),n_score=len(te),fit_regions=len(x),eval_regions=int(part.sum())))
        print(name,len(x),round(time.monotonic()-begin,2),flush=True)
        if name=='final':
            item=dict(model=weights,names=base['names'],signals=[],variant=variant,hidden=hidden,edge=True)
            digest=write_model('region-'+tag,item)
            import zlib
            parsed=json.loads(zlib.decompress((FEATURES/('region-'+tag+'.z')).read_bytes()))
            err=float(np.abs(out['standard'][part]-estimate(base['X'][part],parsed,base['names'])).max())
            assert err<1e-10
            for k in test:
                p=block(k,get(k),variant,hidden)
                assert p['names']==base['names']
                out[k]=np.clip(model(p['X']),0,1)
    assert np.isfinite(out['standard']).all()
    if mass<1:assert np.isfinite(out['domain'][base['I']<len(r)]).all()
    dest=FEATURES/('region-'+tag+'.npz')
    np.savez_compressed(dest,**out)
    meta=dict(tag=tag,method='edge',variant=variant,hidden=hidden,algorithm=algorithm,view='top-224n',guard=True,
        extra=sources,mass=mass,family=family,test=test,fits=history,model=digest,predictions=checksum(dest),
        max_abs_error=err,trainer=checksum(__file__),geometry=checksum('spanver/edges38.py'))
    print('done',tag,export(REPORT/('region-'+tag+'-fit.json'),meta),round(time.monotonic()-begin,2),flush=True)

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('tag')
    p.add_argument('--sources',nargs='*',default=[],choices=['parallel','paraphrase','manual','diverse','rewrite'])
    p.add_argument('--mass',default=0.,type=float)
    p.add_argument('--variant',default='regular',choices=['regular','wide','content'])
    p.add_argument('--hidden',action='store_true')
    p.add_argument('--algorithm',default='ordinary',choices=['localized','present','precision','broad','contrast','focus','ordinary'])
    p.add_argument('--family',default='extra',choices=['extra','rf','adaptive','ridge','wide'])
    p.add_argument('--test',nargs='*',default=['authored','challenge','contrast'],choices=['authored','challenge','contrast','workshop','manualval'])
    train(**vars(p.parse_args()))
