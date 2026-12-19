"""Development-only fit. Text-free model export. No held or archived outputs."""
import json, math, time, hashlib, zlib
from pathlib import Path
import numpy as np
from sklearn.ensemble import ExtraTreesRegressor,RandomForestRegressor
from sklearn.linear_model import LogisticRegression,Ridge
from tools.replay34 import development
from tools.experiment35 import splitval
from tools.fit34 import export
from tools.engine37 import features37,opinions37
from spanver.measurement import hit
OUT=Path('out/series37')
def truth(row):
    a=row['model_output']
    g=[(s['start'],s['end'])for s in row['spans']]
    return [int(bool(g)),int(any(hit((0,len(a)-1),b)for b in g)),
        min(1.,sum(j-i+1 for i,j in g)/len(a)),int((0,len(a)-1) in g)]
def local(row,i,j):
    n=len(row['model_output'])
    g=[(z['start'],z['end'])for z in row['spans'] if (z['start'],z['end'])!=(0,n-1)]
    overlap=sum(max(0,min(b,j)-max(a,i)+1)for a,b in g)
    return [int(any(hit((i,j),p)for p in g)),min(1.,overlap/(j-i+1)),int(overlap>0)]
def tree(cls,x,y,seed,count,depth,leaf,width):
    m=cls(n_estimators=count,min_samples_leaf=leaf,max_depth=depth,random_state=seed,max_features=width,n_jobs=1)
    return export(m.fit(np.array(x),np.array(y)))
def fit(rows,f,idx):
    xs=np.array([f[i][0]for i in idx])
    ys=np.array([truth(rows[i]) for i in idx])
    units,labels=[],[]
    for i in idx:
        for a,b,v in f[i][1]:
            units.append(v)
            labels.append(local(rows[i],a,b))
    mu=xs.mean(axis=0)
    sd=np.maximum(.1,xs.std(axis=0))
    zz=np.clip((xs-mu)/sd,-3.,3.)
    keys=np.zeros((len(idx),4096))
    for k,i in enumerate(idx):
        keys[k,list(f[i][2])]=1.8
    keys[:,(keys>0).sum(axis=0)<5]=0.
    mat=np.column_stack([zz,keys])
    linear=dict(mean=mu.round(7).tolist(),std=sd.round(7).tolist(),terms=[])
    for j in [0,1,2,3]:
        y=ys[:,j]
        y=(y>=.36)if j==2 else y
        reg=LogisticRegression(C=.012,max_iter=600,solver='lbfgs').fit(mat,y)
        coef=reg.coef_[0]
        linear['terms'].append([round(float(reg.intercept_[0]),6),coef[:len(mu)].round(6).tolist(),
                              (1.8*coef[len(mu):]).round(5).tolist()])
    return dict(forest=tree(ExtraTreesRegressor,xs,ys,371,99,9,5,.28),
                bags=tree(RandomForestRegressor,xs,ys,372,42,8,6,.26),
                sentences=tree(ExtraTreesRegressor,units,labels,373,60,8,8,.24),linear=linear)
def main():
    OUT.mkdir(exist_ok=True)
    r,v,f=development()
    halves=splitval(r,v)
    print(len(r),len(v),len(set(f)),[len(x) for x in halves],flush=True)
    rows=r+v
    t=time.time()
    X=[features37(s['model_output'],s['document_text'])for s in rows]
    print('features',len(X),round(time.time()-t,1),flush=True)
    allscores=[]
    for k in range(6):
        idx=[i for i,z in enumerate(f) if k==5 or z not in (k,(k+1)%5)]
        model=fit(r,X,idx)
        probs=[opinions37(x,model)if i not in idx else None for i,x in enumerate(X)]
        allscores.append(probs)
        print('fold',k,len(idx),round(time.time()-t,1),flush=True)
    blob=json.dumps(model,allow_nan=False,separators=(',',':')).encode()
    print('model bytes',len(blob),len(zlib.compress(blob,9)),hashlib.sha256(blob).hexdigest(),flush=True)
    (OUT/'train.json').write_bytes(blob)
    (OUT/'opinion.json').write_text(json.dumps(allscores,separators=(',',':')),'utf8')
if __name__=='__main__':main()
