"""Paired, document-clustered uncertainty. Saved public predictions exclusively."""
from common63 import *
from continuity63 import source
from common62 import val_components
from review63 import REVIEW,PLAN_CLOSE
from freeze63 import read_final,LOCKED
import validation63,single63,recount63
STUDY=RUN/'uncertainty.json'
N=10000
SELECTED=('v7.T','gkf.T','val')
def ratio(n,d):
    assert np.all(d>=0)
    return np.where(d!=0,n,0),np.maximum(1,d)
def columns(x):
    assert x.shape[1]==25 and x.dtype==np.int64 and x.min()>=0
    out={}
    for i,name in enumerate(recount63.LEVELS):
        p,f,n,z=x[:,i*4:i*4+4].T
        out[name+'.P']=ratio(p,p+f)
        out[name+'.R']=ratio(p,p+n)
        out[name+'.F']=ratio(2*p,2*p+f+n)
        if i>=3:out[name+'.Q']=ratio(f,f+z)
    return out
def passed(y):
    good=[]
    for s in ('coverage.F','token.F','answer.F'):
        a,b=y[s];good.append(2*a>=b)
    for s in ('token.Q','answer.Q','candidate.Q'):
        a,b=y[s];good.append(5*a<=2*b)
    return np.logical_and.reduce(good)
def delta(a,b,c,d):
    bound=max(int(np.max(np.abs(x))) for x in (a,b,c,d))
    assert 2*bound**2<2**63
    return a*d-b*c,b*d
def quotient(a,b):
    assert a.shape==b.shape and a.shape[0]>4
    assert (b>0).all() and (np.abs(a)<=b).all()
    # Float ordering is a proposal only. Certify each order statistic as integers.
    n=len(a)
    idx=(0,(n+39)//40-1,(n+1)//2-1,(n*39+39)//40-1,n-1)
    indices=np.argsort(a/b)
    answer=[]
    safe=int(np.max(b))**2<2**63
    for pos in idx:
        i=indices[pos]
        u,v=int(a[i]),int(b[i])
        if safe:
            left=a*v
            right=b*u
            good=int(np.sum(left<right))<=pos<int(np.sum(left<=right))
        else:good=False
        if not good:
            return [str(z) for z in np.take(sorted(F(int(p),int(q)) for p,q in zip(a,b,strict=True)),idx)]
        answer.append(str(F(u,v)))
    return answer
def summarize(y):
    quantiles={}
    for name,(a,b) in y.items():
        single,draws,xout=(0,slice(1,1+N),slice(1+N,None))
        quantiles[name]=dict(point=str(F(int(a[0]),int(b[0]))),
            bootstrap=quotient(a[draws],b[draws]),leave_one_out=quotient(a[xout],b[xout]),
            pos_zero_neg=list(map(int,((a[draws]>0).sum(),(a[draws]==0).sum(),(a[draws]<0).sum()))))
    return quantiles
def paired(good,reference):
    du=good[1:1+N];dv=reference[1:1+N]
    return dict(both=int((du&dv).sum()),only_frozen=int((du&~dv).sum()),only_control=int((~du&dv).sum()),
                neither=int((~du&~dv).sum()))
def multiplicities(size,seed,n=N):
    rng=np.random.Generator(np.random.PCG64(seed))
    counts=np.empty((n,size),np.int64)
    h=hashlib.sha256()
    for first in range(0,n,100):
        m=min(n-first,100)
        idx=rng.integers(0,size,size=(m,size),dtype=np.int64)
        h.update(idx.astype('<i8',copy=False).tobytes())
        ix=(np.arange(m)[:,None]*size+idx).reshape(-1)
        counts[first:first+m]=np.bincount(ix,minlength=m*size).reshape(m,size)
    assert np.all(counts.sum(1)==size)
    return counts,h.hexdigest()
def combine(clusters,table,draw):
    data=np.asarray(table,dtype=np.int64)
    assert sorted(i for ids in clusters for i in ids)==list(range(len(table)))
    a=np.asarray([np.sum(data[cluster],axis=0) for cluster in clusters],dtype=np.int64)
    x=a.sum(0)
    # Each cluster contributes a sum of all its member rows.
    bo=draw@a
    assert np.array_equal(bo[0],a[np.repeat(np.arange(len(a)),draw[0])].sum(0))
    assert np.array_equal(x,data.sum(0))
    return np.vstack((x,bo,x-a))
def settings(study,truth,versions,clusters,seed):
    assert len(clusters)==(131 if study=='val' else 533)
    refs=[recount63.evidence(r) for r in truth]
    draw,indices=multiplicities(len(clusters),seed)
    summary={}
    base=None
    for name,(coords,expected) in versions.items():
        table=[fn(p) for fn,p in zip(refs,coords,strict=True)]
        arr=combine(clusters,table,draw)
        assert arr[0].tolist()==list(expected)
        assert arr.shape==(1+N+len(clusters),25)
        values=columns(arr)
        good=passed(values)
        assert all(bool(good[i])==recount63.passes(arr[i].tolist()) for i in (0,1,20,2000,9999,N,N+1,-1))
        estimation=summarize(values)
        detail=dict(counts=arr[0].tolist(),coordinates=digest(coords),
           raw_matrix=hashlib.sha256(arr.astype('<i8',copy=False).tobytes()).hexdigest(),
           metrics=estimation,pass_D=bool(good[0]),bootstrap_pass_D=int(good[1:N+1].sum()),
           omit_pass_D=int(good[N+1:].sum()))
        if base is None:base=(values,good)
        else:
            reference,primary=base
            detail.update(frozen_minus_control=summarize({k:delta(*reference[k],*v) for k,v in values.items()}),
                          paired_bootstrap=paired(primary,good))
            assert sum(detail['paired_bootstrap'].values())==N
        summary[name]=detail
        print(study,name,'D',int(good[0]),'bootstrap',detail['bootstrap_pass_D'],'leave one',detail['omit_pass_D'],flush=True)
    return dict(seed=seed,scheme=study,cluster_count=len(clusters),n=len(truth),clusters=digest(clusters),
                resampling=indices,results=summary)
def main():
    assert plan('completion')==PLAN_CLOSE
    frozen=read_final()
    it=frozen['item']; name=frozen['primary']
    g,v,t,split,groups,receipt=source()
    scores=frozen['open']['rows']
    packed=unpack(RUN/it['stage']/'coords.z')
    schemes={}
    prev=read(REVIEW/'controls.json')['metrics']
    d62=unpack(RUN/'oldrun/D/P_coords.z')
    for k,s in enumerate(SCHEMES):
        scope=s+'.T'
        controls=unpack(RUN/'audit'/(s+'_control.z'))[scope]
        versions={name:(packed[scope][str(it['index'])],scores[k])}
        for ctrl in ('p0_N','D-P-25858','raw','p5_N'):
            pts=d62[scope]['25858'] if ctrl=='D-P-25858' else controls[ctrl]
            versions[ctrl]=(pts,prev[scope][ctrl]['total'])
        schemes[scope]=settings(scope,g,versions,groups,631234+k)
    old=read(REVIEW/'open150_previous.json')
    assert old['coordinates']==single63.BACKUP==sha(single63.REFERENCE)
    histories=unpack(single63.REFERENCE)
    outputs=validation63.records(it)[0]
    versions={name:([recount63.tos(o['spans']) for o in outputs],scores[2])}
    for ctrl in ('rule53','D-P-25858','compact'):
        versions[ctrl]=(histories[ctrl],old['metrics'][ctrl]['total'])
    schemes['val']=settings('val',v,versions,val_components(v),631236)
    assert tuple(schemes)==SELECTED
    return lock(STUDY,dict(utc=now(),plan=PLAN_CLOSE,frozen=sha(LOCKED),primary=name,code=sha(Path(__file__)),
         scopes=schemes,N=N,generator='NumPy PCG64, integers dtype=int64',numpy=np.__version__,
         quantile_levels=['min','1/40','1/2','39/40','max'],method='inverted_cdf',comparison='frozen minus control'))
def selftest():
    random=np.random.Generator(np.random.PCG64(1234))
    for size in (5,131,533,10000):
        for limit in (1,32,10**10):
            a=random.integers(-limit,limit+1,size);b=np.abs(a)+random.integers(1,limit+1,size)
            z=sorted(F(int(u),int(v)) for u,v in zip(a,b,strict=True))
            assert quotient(a,b)==[str(z[math.ceil(q*size)-1 if q else 0]) for q in map(F,[0,'1/40','1/2','39/40',1])]
    for size in (30,131,533):
        counts,h=multiplicities(size,123,207)
        idx=np.random.Generator(np.random.PCG64(123)).integers(0,size,size=(207,size),dtype=np.int64)
        assert hashlib.sha256(idx.astype('<i8',copy=False).tobytes()).hexdigest()==h
        assert all(np.array_equal(c,np.bincount(t,minlength=size)) for c,t in zip(counts,idx,strict=True))
    rows=random.integers(0,45,(200,25),dtype=np.int64)
    rows[0,:]=0
    obs=columns(rows)
    assert passed(obs).tolist()==[recount63.passes(v) for v in rows.tolist()]
    for i,row in enumerate(rows):
        rates=[f for block in recount63.read25(row) for f in recount63.fractions(block) if f is not None]
        assert rates==[F(int(a[i]),int(b[i])) for a,b in obs.values()]
    print('exact quantiles, variance of counts and thresholds OK')
if __name__=='__main__':
    if sys.argv[1:]==['--self-test']:selftest()
    else:
        assert len(sys.argv)==1
        main()
        print(sha(STUDY))
