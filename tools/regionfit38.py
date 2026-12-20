"""Estimate localization utility with strict fold-specific fits and source exclusion."""
import argparse,json,time,zlib
import numpy as np
from tools.scoreboard38 import data,ROOT,REPORT,export
from tools.corpus38 import get
from tools import encode38,layout38
from tools.fit38 import indices
from tools.portable38 import compact,write_model,FEATURES
from spanver.readout38 import predict
from spanver.fact38 import checksum
from spanver.grounds38 import scores
from spanver.lattice38 import semantic
from spanver.support38 import attach
from tools.guardvec38 import read as guard_read

NLI=('semantic','contradiction','scope','grounded','transfer','novelty','quantity','absent','gap')
BOTH=('guard','semantic','contradiction','scope','grounded','novelty','quantity','hybrid','agree','verify')
NO_LEAK=('relative_start','relative_end','left_missing','right_missing','r_list','r_attribution','start','end','quoted','qmark','doc_')


def block(group,rows,view,guard,restricted):
    matrix=layout38.load(group,rows)
    x=matrix['L']
    names=list(map(str,matrix['names']))
    keys=[]
    if restricted:
        keep=[j for j,k in enumerate(names)if not any(w in k for w in NO_LEAK) and k not in ('chars','length','terms','global_terms','breaks','total_units')]
        names=[names[j]for j in keep];x=x[:,keep]
    if view!='lex':
        base=encode38.load(group,[view],rows)
        signals=scores(base)
        if guard:
            attach(signals,base,guard_read(group,rows=rows))
            for z in signals:z['agree']=np.minimum(z['semantic'],z['guard'])
        keys=list(BOTH if guard else NLI)
        feat,n=semantic(base,matrix['D'],matrix['K'],signals,keys)
        x=np.column_stack([x,feat])
        names+=n
    assert x.shape==(len(matrix['K']),len(names))
    return dict(X=x,Y=matrix['Y'],I=matrix['K'],names=names,keys=keys,rows=rows)


def fitting(data,selected,mass,conditional):
    i=data['I']
    mask=np.isin(i,selected)
    if conditional:mask&=np.array([bool(r['spans'])for r in data['rows']])[i]
    present=np.array([1. if r['spans']else .84 for r in data['rows']])
    base=present[i[mask]]/(np.bincount(i)[i[mask]]**.76)
    if base.size==0:raise ValueError('empty sample')
    return data['X'][mask],data['Y'][mask],base*mass/base.sum()


def model_factory(family,seed,X,Y,w):
    w=w/w.mean()
    if family in ('extra','adaptive','wide','rf'):
        from sklearn.ensemble import ExtraTreesRegressor,RandomForestRegressor
        learner=RandomForestRegressor if family=='rf' else ExtraTreesRegressor
        ctor=learner(n_estimators=64 if family!='wide' else 88,
                random_state=seed,max_features=.13 if family!='adaptive' else .08,
                min_samples_leaf=6 if family=='wide'else 12,
                max_depth=10 if family=='wide'else 8,n_jobs=1)
        fitted=ctor.fit(X,Y,sample_weight=w)
        return fitted.predict,compact('extra',fitted)
    if family=='ridge':
        from tools.fit38 import build
        ph,m=build('ridge',X,Y,w,seed)
        return ph,compact('ridge',m)
    raise ValueError('model kind')


def train(tag,view='lex',guard=False,extra=None,mass=.45,conditional=False,restricted=False,family='extra',test=None):
    start=time.time()
    r,v,f,h=data()
    external=extra or []
    assert not set(external)-{'parallel','paraphrase','mixture','auxiliary','diverse','rewrite','manual'}
    assert not set(test or [])-{'authored','challenge','contrast'}
    assert 0.<=mass<=1.
    if not external:mass=0.
    tables={'gold':block('gold',r+v,view,guard,restricted)}
    for name in external+(test or []):
        tables[name]=block(name,get(name),view,guard,restricted)
    base=tables['gold']
    assert all(t['names']==base['names']for t in tables.values())
    print(tag,'features',base['X'].shape,'additional',[(k,tables[k]['X'].shape)for k in external],flush=True)
    out={}
    extra_fit=[fitting(tables[k],np.arange(len(tables[k]['rows'])),mass/len(external),conditional)for k in external]
    history=[]
    tasks=indices(r,v,f)if mass<1. else [('final',np.array([],dtype=int),np.arange(len(r)+len(v)))]
    for s,(name,tr,te)in enumerate(tasks):
        components=extra_fit[:]
        if mass<1.:components=[fitting(base,tr,1.-mass,conditional)]+components
        xx,yy,ww=[np.concatenate(arrays)for arrays in zip(*components)]
        model,raw=model_factory(family,38120+s*97,xx,yy,ww)
        is_unit=np.isin(base['I'],te)
        arm='domain' if name in ('ruscibench','sberquad','mfava')else 'standard'
        if arm not in out:out[arm]=np.full(base['Y'].shape,np.nan,dtype='f8')
        if not np.isnan(out[arm][is_unit]).all():raise ValueError('overlap')
        out[arm][is_unit]=np.clip(model(base['X'][is_unit]),0,1)
        history.append(dict(name=name,samples=len(tr),train_regions=len(yy),eval_regions=int(is_unit.sum())))
        if name=='final':
            weights=dict(model=raw,names=base['names'],signals=base['keys'],view=view,guard=guard)
            checksum_export=write_model('region-'+tag,weights)
            exported=json.loads(zlib.decompress((FEATURES/('region-'+tag+'.z')).read_bytes()))
            q=predict(exported['model'],base['X'][is_unit])
            err=float(np.max(abs(q-out['standard'][is_unit])))
            assert err<1.e-10
            for k in test or []:
                out[k]=np.clip(model(tables[k]['X']),0,1)
        print(name,len(yy),int(is_unit.sum()),round(time.time()-start,2),flush=True)
    assert np.isfinite(out['standard']).all()
    if 'domain'in out:
        assert np.isfinite(out['domain'][base['I']<len(r)]).all()
    path=FEATURES/('region-'+tag+'.npz')
    np.savez_compressed(path,**out)
    meta=dict(tag=tag,view=view,guard=guard,extra=external,mass=mass,conditional=conditional,restricted=restricted,family=family,test=test,
            fits=history,model=checksum_export,predictions=checksum(path),max_abs_error=err,trainer=checksum(__file__),geometry=checksum('spanver/lattice38.py'))
    export(REPORT/('region-'+tag+'-fit.json'),meta)
    print(path,err,checksum_export,flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('tag')
    p.add_argument('--view',default='lex')
    p.add_argument('--guard',action='store_true')
    p.add_argument('--extra',nargs='*',default=[])
    p.add_argument('--mass',type=float,default=.45)
    p.add_argument('--conditional',action='store_true')
    p.add_argument('--restricted',action='store_true')
    p.add_argument('--family',default='extra')
    p.add_argument('--test',nargs='*',default=['authored','challenge'])
    train(**vars(p.parse_args()))
