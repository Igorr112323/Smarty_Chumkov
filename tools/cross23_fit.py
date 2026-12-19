"""Train on A alone, with optional separate evidence sources. No test-group labels used."""
import numpy as np,json,gzip
from tools.pivot_prepare import OUT,cache,rows,store,read
from spanver.cross23_span import anatomy,overlap
def fit(X,Y,w):
    avg=np.average(X,weights=w,axis=0)
    dev=np.maximum(.15,np.sqrt(np.average((X-avg)**2,weights=w,axis=0)))
    z=np.column_stack((np.ones(len(X)),np.clip((X-avg)/dev,-4,4)))
    def train(y):
        b=np.zeros(z.shape[1]);b[0]=np.log((w@y+.5)/(w@(1-y)+.5))
        penalty=np.eye(len(b))*62;penalty[0,0]=.15
        for i in range(8):
            q=1/(1+np.exp(-np.clip(z@b,-30,30)))
            H=z.T@((w*q*(1.-q))[:,None]*z)+penalty
            delta=np.linalg.solve(H,z.T@(w*(q-y))+penalty@b)
            b-=delta
            if np.max(abs(delta))<1.e-6:break
        return [avg.tolist(),dev.tolist(),float(b[0]),b[1:].tolist()]
    return [train(y) for y in Y.T]
def build():
    data=rows()+cache('new23')
    features=cache('features')
    with gzip.open('tools/pivot_lm.json.gz','rt',encoding='utf8') as f:lm=json.load(f)
    X=[];ids=[];labs=[];weight=[];intervals=[]
    for i,d in enumerate(data):
        a=d['model_output'];gold=[(s['start'],s['end']) for s in d['spans']]
        parts=features[i][1] if i<701 else []
        windows=list(anatomy(a,d['document_text'],parts,lm))
        same=[max([overlap(lr,g) for g in gold]+[0.]) for lr,x in windows]
        n=max(1,len(windows));hits=max(1,sum(x>=.5 for x in same))
        for ((l,h),x),iou in zip(windows,same):
            ids.append(i);intervals.append([l,h]);X.append(x)
            pure=sum(max(0,min(h,q)-max(l,p)+1) for p,q in gold)/(h-l+1)
            labs.append([iou>=.5,iou**3,min(1.,pure)])
            weight.append(2.25/hits if iou>=.5 else 1./np.sqrt(n))
        if i%250==0:print('text',i,len(X),flush=True)
    np.savez_compressed(OUT/'23-regions.npz',X=np.asarray(X,np.float32),Y=np.asarray(labs,float),
           w=np.asarray(weight),i=np.asarray(ids,int),lr=np.asarray(intervals,int))
    print('matrix',len(X),len(X[0]),flush=True)
def run():
    if not (OUT/'23-regions.npz').exists():build()
    with np.load(OUT/'23-regions.npz',allow_pickle=False) as f:
        X,Y,w,i,lr=[f[name] for name in ('X','Y','w','i','lr')]
    groups=np.array(['real']*701+[r['group'] for r in cache('new23')])
    folds=read(OUT/'22-split.json')
    models={}
    only=i<701
    plan={'plain':[],'muserc':['muserc'],'danetqa':['danetqa'],'invent':['properties'],
          'all':['muserc','danetqa','properties'],'full':['muserc','danetqa','properties']}
    for family,extras in plan.items():
        ensemble=[]
        for k,block in enumerate(folds+[{}]):
            train=list(range(551)) if k==5 else block['train']+(block['c'] if family=='full' else [])
            if k!=5:assert set(train).isdisjoint(block['t'])
            use=np.isin(i,train)|np.isin(groups[i],extras)
            W=w[use]*np.where(only[use],1.,.075)
            ensemble.append(fit(X[use].astype(float),Y[use],W))
        models[family]=ensemble
        print(family,flush=True)
    with gzip.GzipFile('tools/cross23_heads.json.gz','wb',mtime=0) as f:
        f.write(json.dumps({n:v[-1] for n,v in models.items()},separators=(',',':')).encode())
    ids=i[only];x=X[only].astype(float);coords=lr[only].tolist()
    for tag in ('v','t','c'):
        cases=cache('cross23-'+tag)
        result={}
        for family,ensemble in models.items():
            if family=='full' and tag=='c':continue
            scores=[]
            for model in ensemble[:5]:
                values=[]
                for avg,dev,b,coef in model:
                    q=b+np.clip((x-avg)/dev,-4.,4.)@coef
                    values.append(1/(1+np.exp(-np.clip(q,-32,32))))
                scores.append(np.array(values).T)
            result[family]=[[[coords[j],[round(p,7) for p in scores[k][j]]] for j in np.flatnonzero(ids==idx)] for k,idx,_ in cases]
        store('post23-'+tag,result)
        print(tag,len(cases),flush=True)
if __name__=='__main__':run()
