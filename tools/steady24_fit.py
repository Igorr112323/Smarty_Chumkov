"""Regularised document and token classifiers. Only non-target labels go to a model."""
from tools.pivot_prepare import rows,OUT,read,cache,store
from spanver.steady24_features import text_features,estimate
import numpy as np
import gzip,json,sys
from scipy.optimize import minimize
from scipy.special import expit
SOURCES={'base':(), 'rbr':('rbr',),'tydi':('tydi',),'both':('rbr','tydi')}
def read_features(path):
    with np.load(OUT/path,allow_pickle=False) as file:
        n=file['size'];x=file['x'];d=file['d'];lr=file['lr'];pos=0
        assert n.sum()==len(lr)==len(x) and len(d)==len(n)
        for i,sz in enumerate(n):
            yield lr[pos:pos+sz],x[pos:pos+sz],d[i]
            pos+=sz

def logistic(X,Y,W,penalty):
    mu=np.average(X,axis=0,weights=W)
    scale=np.maximum(.025,np.sqrt(np.average((X-mu)**2,axis=0,weights=W)))
    Z=np.clip((X-mu)/scale,-4.,4.)
    p=np.clip(np.average(Y,axis=0,weights=W),.015,.985)
    initial=np.log(p/(1.-p))
    target=W[:,None]*Y
    def obj(params):
        w=params.reshape(-1,len(p))
        s=Z@w[1:]+w[0]
        val=(np.logaddexp(0,s)*W[:,None]-s*target).sum()+.5*penalty*(w[1:]**2).sum()
        g=expit(s)*W[:,None]-target
        return val,np.vstack((g.sum(0),Z.T@g+penalty*w[1:])).ravel()
    init=np.zeros((1+X.shape[1],len(p)));init[0]=initial
    out=minimize(obj,init.ravel(),jac=True,method='L-BFGS-B',options=dict(maxiter=90,ftol=1e-8))
    v=out.x.reshape(-1,len(p))
    assert np.isfinite(v).all()
    return [mu.tolist(),scale.tolist(),v[1:].tolist(),v[0].tolist()]
def train(profiles,labels,indices):
    body=[profiles[j] for j in indices]
    w=np.asarray([1. if i<551 else .18 for i in indices])
    assert not any(551<=j<701 for j in indices)
    cat=np.asarray([labels[j][0] for j in indices])
    Y=np.column_stack((cat!=0,cat==2,cat==1)).astype(float)
    sem=logistic(np.stack([np.concatenate(r[0]) for r in body]),Y,w,1900.)
    summary=logistic(np.stack([np.concatenate(r[0][:2]) for r in body]),Y,w,600.)
    a=[];b=[];weight=[]
    for i,r,c,w0 in zip(indices,body,cat,w,strict=True):
        if c!=1:continue
        v=labels[i][1].astype(float);n=len(v)
        a.append(r[1]);b.append(v);weight.extend([w0*40/n]*n)
    words=logistic(np.vstack(a),np.concatenate(b)[:,None],np.asarray(weight),1100.)
    return dict(semantic=sem,summary=summary,words=words)

def build(aux):
    ds=rows()+aux;profiles=[];labels=[]
    def features():
        yield from read_features('24-contrast.npz')
        if aux:yield from read_features('24-aux.npz')
    for i,(r,rec) in enumerate(zip(ds,features(),strict=True)):
        a=r['model_output']
        profile=text_features(a,r['document_text'],rec)
        profiles.append(profile)
        if 551<=i<701:
            labels.append(None);continue
        span=[(s['start'],s['end']) for s in r['spans']]
        cat=int(bool(span))+int(any(2*(h-l+1)>=len(a) for l,h in span))
        mark=np.zeros(len(rec[0]),bool)
        for l,h in span:mark|=(rec[0][:,0]<=h)&(rec[0][:,1]>l)
        labels.append((cat,mark))
    return profiles,labels
def main(families):
    aux=cache('aux24') if any(x!='base' for x in families) else []
    profiles,labels=build(aux)
    pieces=read(OUT/'22-split.json')
    for name in families:
        extra=[701+j for j,r in enumerate(aux) if r['group'] in SOURCES[name]]
        scores={}
        for k,block in enumerate(pieces+[None]):
            main=list(range(551)) if block is None else block['train']+block['c']
            if block:
                assert sorted(main+block['t'])==list(range(551)) and not set(main)&set(block['t'])
            model=train(profiles,labels,main+extra)
            if block is None:
                with gzip.GzipFile('tools/steady24_'+name+'.json.gz','wb',mtime=0) as f:
                    f.write(json.dumps(model,separators=(',',':')).encode())
            else:
                for i in block['t']+list(range(551,701)):
                    scores[str((k,i))]=estimate(profiles[i],model)[:3]
            print('model',name,k,len(main),len(extra),flush=True)
        assert len(scores)==1301
        store('24-pred-'+name,scores)
    store('24-offsets',[r[2].tolist() for r in profiles[:701]])
if __name__=='__main__':main(sys.argv[1:] or list(SOURCES))
