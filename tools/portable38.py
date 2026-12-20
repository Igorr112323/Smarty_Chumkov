"""Deterministic refit/export of development regressors; numeric self-test against saved predictions."""
import argparse,json,zlib
import numpy as np
from tools.scoreboard38 import data,ROOT,REPORT,export,sha
from tools.corpus38 import get
from tools.encode38 import load
from tools.fit38 import take,targets,build
from tools.compare38 import read_scores
from spanver.readout38 import apply
from spanver.fact38 import checksum

FEATURES=ROOT/'experts'


def compact(family,m):
    if family in ('extra','rf','deep'):
        saved=[]
        for tr in m.estimators_:
            g=tr.tree_
            tree=[]
            for i in range(g.node_count):
                j=int(g.feature[i])
                if j<0:tree.append(g.value[i,:,0].tolist())
                else:tree.append([j,float(g.threshold[i]),int(g.children_left[i]),int(g.children_right[i])])
            saved.append(tree)
        return dict(kind='tree',trees=saved)
    mu,sd,obj=m
    if family=='ridge':
        coef=obj.coef_.tolist()
        bias=obj.intercept_.tolist()
    elif family=='linear':
        coef=[];bias=[]
        for z in obj:
            if isinstance(z,float):
                coef.append([0.]*len(mu));bias.append(100 if z else -100)
            else:
                coef.append(z.coef_[0].tolist());bias.append(float(z.intercept_[0]))
    else:raise ValueError('unsupported model type')
    return dict(kind='ridge' if family=='ridge' else 'logit',coef=coef,
                intercept=bias,mu=mu.tolist(),sd=sd.tolist())


def write_model(name,weights):
    b=json.dumps(weights,separators=(',',':'),ensure_ascii=False,allow_nan=False).encode()
    z=zlib.compress(b,8)
    FEATURES.mkdir(exist_ok=True,parents=True)
    (FEATURES/(name+'.z')).write_bytes(z)
    return sha(z)


def params(name):
    record=json.loads((REPORT/('export-'+name+'.json')).read_bytes())
    z=(FEATURES/(name+'.z')).read_bytes()
    assert sha(z)==record['model']
    return json.loads(zlib.decompress(z))


def train(tag,w,groups,name):
    spec=json.loads((ROOT/('fit-'+tag+'.json')).read_bytes())
    assert abs(sum(w.values())-1.)<1.e-8 and set(w)<=set(spec['families'])
    group=spec['group']
    views=spec['views']
    r,v,folds,halves=data()
    rows=r+v if group=='gold'else get(group)
    mat=load(group,views,rows)
    n=len(r)if group=='gold' else len(rows)
    seed=spec['folds'][-1]['seed']
    X,U,I=take(mat,spec['columns'],spec['unit_columns'])
    Y,Z=targets(rows,mat)
    mask=I<n
    weights=(1./np.maximum(1,np.bincount(I)[I[mask]])**.45)
    weights/=np.mean(weights)
    out=dict(tag=tag)
    diagnostics={}
    for branch,columns,x,y,s,increment in [('head',spec['columns'],X[:n],Y[:n],np.ones(n),0),
            ('unit',spec['unit_columns'],U[mask],Z[mask],weights,1)]:
        parts=[]
        for family,weight in w.items():
            ph,model=build(family,x,y,s,seed+increment)
            parts.append((weight,compact(family,model)))
        out[branch]=dict(columns=columns,blend=parts)
        print('export',name,branch,len(x),flush=True)
    fingerprint=write_model(name,out)
    copied=json.loads(zlib.decompress((FEATURES/(name+'.z')).read_bytes()))
    saved={}
    for target in ('gold',*groups):
        other=r+v if target=='gold'else get(target)
        view=views or (['top-224'] if target=='gold'else [])
        matrix=load(target,view,other)
        scores=apply(matrix,copied)
        for k,a in zip(('x','u'),scores):saved[target+'_'+k]=a
        if target=='gold' or target in spec['test']:
            refs=read_scores(tag,'standard' if target==group=='gold' else target,w)
            if target==group=='gold':
                val=[np.arange(len(other))>=n,matrix['I']>=n]
            else:
                val=[slice(None),slice(None)]
            maximum=max(float(np.max(np.abs(a[h]-b[h])))for a,b,h in zip(scores,refs,val))
            if maximum>1.e-10:raise ValueError(('detector mismatch',target,maximum))
            diagnostics[target]=dict(max_abs_error=maximum)
        print('checked',name,target,len(other),diagnostics.get(target,'new stress'),flush=True)
    path=FEATURES/(name+'.npz')
    np.savez_compressed(path,**saved)
    info=dict(id=name,group=group,source=tag,fit_sha=spec['sha'],blend=w,rows=n,
        checks=diagnostics,model=fingerprint,predictions=checksum(path),seed=seed,groups=groups,
        exporter=checksum(__file__),runtime=checksum('spanver/readout38.py'))
    export(REPORT/('export-'+name+'.json'),info)
    print('weights',name,fingerprint,(FEATURES/(name+'.z')).stat().st_size,flush=True)


def score(name,group,arm='standard'):
    meta=json.loads((REPORT/('export-'+name+'.json')).read_bytes())
    path=FEATURES/(name+'.npz')
    assert meta['predictions']==checksum(path)
    if group=='gold' and meta['group']=='gold':
        # Never return final in-sample predictions for development.
        return read_scores(meta['source'],arm,meta['blend'])
    with np.load(path)as p:return p[group+'_x'],p[group+'_u']


if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('name')
    p.add_argument('tag')
    p.add_argument('weights',nargs='+')
    p.add_argument('--groups',nargs='*',default=['authored','challenge'])
    opt=p.parse_args()
    w={k:float(s)for k,s in [t.split('=')for t in opt.weights]}
    train(opt.tag,w,opt.groups,opt.name)
