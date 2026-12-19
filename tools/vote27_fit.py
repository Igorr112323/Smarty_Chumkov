"""Document-group cross validation for the last layer alone; earlier stages are frozen."""
from tools.steady24_select import development,cache,OUT,read,dump,store,Path
from tools.steady24_freeze import fingerprint
from spanver.v7_inputs import components
from spanver.vote27_policy import profile,decide
from tools.steady24_measure import Meter
import numpy as np
import hashlib
LOCK=Path('tools/vote27_lock.json')
def learn(X,y,w,paired):
    X=np.array(X);y=np.array(y);w=np.array(w)
    mu=np.zeros(X.shape[1]) if paired else np.average(X,axis=0,weights=w)
    scale=np.maximum(.1,np.sqrt(np.average((X-mu)**2,axis=0,weights=w)))
    v=np.clip((X-mu)/scale,-3.,3.)
    b=0. if paired else np.average(y,weights=w)
    coef=np.linalg.solve(v.T@(v*w[:,None])+160.*np.eye(v.shape[1]),v.T@(w*(y-b)))
    return [mu.tolist(),scale.tolist(),b,coef.tolist()]
def fit(records):
    a,b,c=[],[],[];d,e,f=[],[],[]
    for z,gains in records:
        diff=np.asarray(z['X'])-z['X'][0]
        k=len(gains)-1
        if k:
            a.extend(diff[1:]);b.extend(np.array(gains[1:])-gains[0]);c.extend([.1/k]*k)
        d.append(z['gate']);e.append(gains[0]);f.append(.1)
    return dict(move=learn(a,b,c,True),gate=learn(d,e,f,False))
def grouped(ds):
    rows=[dict(r,split='train') for r in ds[551:]]
    cc=components(rows)
    result={};sizes=[0]*5
    def key(g):
        x=sorted(rows[j]['document_text'] for j in g)
        return -len(g),hashlib.sha256('\n'.join(x).encode()).digest()
    for group in sorted(cc,key=key):
        k=int(np.argmin(sizes));sizes[k]+=len(group)
        for i in group:result[551+i]=k
    assert len(result)==150 and all(len({result[551+j] for j in g})==1 for g in cc)
    return result,sizes,len(cc)
def main():
    m,bags=development()
    ds=m.rows
    lock=read(Path('tools/shape25_lock.json'))
    prior=lock['prior']
    blend=cache('24-blend-two')
    group=[cache('24-val-'+name) for name in ('base','both')]
    cov=cache('24-coverage')
    which,sizes,num=grouped(ds)
    seq=[];train=[]
    for j,(k,i,u,z) in enumerate(bags):
        d=ds[i];a=d['model_output']
        record=profile(a,d['document_text'],z,blend[j],[g[j] for g in group],cov[str((u,i))],prior)
        seq.append(record)
        if record['force'] is not None:continue
        def gain(y):
            r=m.one(i,(y,))[0]
            # Linearised break-even utility at F1=0.50, including token cost.
            return r[0]-.25+.25*(r[3]-.25*(r[3]+r[4]))/max(1,sum(r[3:7]))
        train.append((which[i],record,[gain(y) for y in record['options']]))
    heads=[fit([(z,g) for f,z,g in train if f!=k]) for k in range(5)]
    checks={}
    for mode in ['prior','positions','complete']:
        pp=[decide(z,heads[which[i]],mode) for (k,i,u,state),z in zip(bags,seq,strict=True)]
        report=[m.measure(bags[j:j+750],pp[j:j+750],True)[0] for j in (0,750)]
        checks[mode]=report
        print(mode,[(r['raw'][:3],round(r['span'],5),round(r['token'],5),round(r['token_fpr'],5)) for r in report],flush=True)
    approved=all(v['valid'] and v['span']>u['span'] for u,v in zip(checks['prior'],checks['complete']))
    dump(OUT/'27-val.json',dict(group_count=num,sizes=sizes,metrics=checks,admitted=approved))
    for p in ['spanver/vote27_policy.py','tools/vote27_fit.py']:
        lock['inputs'][p]=fingerprint(p)
    cfg=dict(prior=prior,head=fit([(z,g) for f,z,g in train]) if approved else None)
    dump(LOCK,dict(version=27,protocol='ec6aba3e6e2a881cdc6982d6e8d797e688a2964b',inputs=lock['inputs'],cfg=cfg,admitted=approved))
    print(num,sizes,'approved',approved,flush=True)
if __name__=='__main__':main()
