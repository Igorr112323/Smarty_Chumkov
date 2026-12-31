"""Exact gate comparisons and paired sampling intervals on approved aggregates.
No file read by this module. Labelled bootstrap resamples are supplied by caller.
"""
import hashlib
import numpy as np
from fractions import Fraction as F
N=20000
A='coverage_F1';B='one_F1';C='iou_F1';D='tokens_F1';E='answers_F1'
G='tokens_FPR';H='answers_FPR';J='audit_FPR'
NAMES=(A,B,C,D,E,G,H,J)
RULES=(
 ('D1',A,'>=',F(1,2)),('D2',D,'>=',F(1,2)),('D3',E,'>=',F(1,2)),
 ('D4',G,'<=',F(2,5)),('D5',H,'<=',F(2,5)),('D6',J,'<=',F(2,5)),
 ('D1.1',B,'>=',F(1,2)),('D1.IoU',C,'>=',F(1,2)),
 ('M1',C,'>=',F(11,20)),('M2',D,'>=',F(29,50)),('M3',E,'>=',F(13,20)),
 ('M4',G,'<=',F(7,20)),('M5',H,'<=',F(3,10)),('M6',J,'<=',F(1,5)))
SCOPES={'D':tuple(x[0] for x in RULES[:6]),'D_one':('D1.1','D2','D3','D4','D5','D6'),
        'D_iou':('D1.IoU','D2','D3','D4','D5','D6'),'M1_M6':tuple(x[0] for x in RULES[-6:])}
def raw(v):
    assert len(v)==25 and all(type(i) is int and i>=0 for i in v)
    out={}
    for j,name in enumerate(NAMES):
        pos=4*(j if j<5 else j-2)
        p,q,r,t=v[pos:pos+4]
        m,n=(2*p,2*p+q+r) if j<5 else (q,q+t)
        out[name]=[p,q,r,t if pos>=12 else None,m,n]
    return out
def targets(v):
    rows=raw(v)
    for rule,name,op,level in RULES:
        tp,fp,fn,tn,a,b=rows[name]
        actual=F(a,b) if b else F(0)
        diff=(actual-level) if op=='>=' else (level-actual)
        res=dict(rule=rule,metric=name,op=op,threshold=str(level),TP=tp,FP=fp,FN=fn,TN=tn,
                 numerator=a,denominator=b,value=str(actual),gap=str(diff),passed=diff>=0,
                 outside=v[24] if name==J else None)
        if op=='>=':
            needed=-((-level.numerator*b)//(level.denominator*2))
            res.update(required_TP=needed,missing_TP=max(0,needed-tp),cap_FP=None,excess_FP=None)
        else:
            cap=level.numerator*b//level.denominator
            res.update(required_TP=None,missing_TP=None,cap_FP=cap,excess_FP=max(0,fp-cap))
        yield res
def aggregate(v):
    tab={z['rule']:z['passed'] for z in targets(v)}
    return {k:all(tab[i] for i in ids) for k,ids in SCOPES.items()}
def pairs(x):
    y=np.asarray(x,dtype=np.int64)
    assert y.ndim==2 and y.shape[1]==25 and np.all(y>=0)
    out={}
    for i,name in enumerate(NAMES):
        j=4*(i if i<5 else i-2)
        p,q,r,t=y[:,j:j+4].T
        a,b=(2*p,2*p+q+r) if i<5 else (q,q+t)
        out[name]=np.stack((a,np.maximum(1,b)),axis=1)
    return out
def checks(values):
    truth={}
    for code,n,op,c in RULES:
        a,b=values[n].T
        truth[code]=a*c.denominator>=c.numerator*b if op=='>=' else a*c.denominator<=c.numerator*b
    return {k:np.logical_and.reduce([truth[j] for j in ids]) for k,ids in SCOPES.items()}
def resampling(groups,seed,n):
    assert sorted(i for u in groups for i in u)==list(range(n)) and all(groups)
    k=len(groups)
    mat=np.empty((N+1,k),np.float64)
    rng=np.random.default_rng(seed)
    # Stream the same NumPy int64 sequence as one matrix with N rows.
    for start in range(0,N,250):
        sample=rng.integers(k,size=(250,k),dtype=np.int64)
        sample+=np.arange(250)[:,None]*k
        mat[1+start:1+start+250]=np.bincount(sample.ravel(),minlength=250*k).reshape(250,k)
    mat[0]=1.
    assert np.all(mat.sum(1)==k)
    fingerprint=hashlib.sha256(mat.astype('<u2').tobytes()).hexdigest()
    def bootstrap(x):
        assert x.shape==(n,25)
        z=np.stack([x[group].sum(0,dtype=np.int64) for group in groups],axis=0)
        assert z.min()>=0 and int(z.max())*k<2**50
        out=mat@z.astype(np.float64)
        assert np.array_equal(out,out.astype(np.int64)) and np.array_equal(out[0],x.sum(0))
        return pairs(out.astype(np.int64))
    return bootstrap,fingerprint
def difference(y,ref):
    a,b=y.T;c,d=ref.T
    assert int(np.max(np.abs(y)))*int(np.max(np.abs(ref)))*2<2**62
    return np.stack((a*d-b*c,b*d),axis=1)
def intervals(y):
    """Exact rational interpolation for positions .025 and .975 on 20 000 draws."""
    a,b=y.T
    assert len(a)==N+1 and np.all(b>0)
    point=F(int(a[0]),int(b[0]))
    a,b=a[1:],b[1:]
    ranks=np.argsort(a/b,kind='stable')
    bound=int(np.max(np.abs(y)))
    def order(k):
        i=ranks[k]
        f=F(int(a[i]),int(b[i]))
        if max(f.denominator,abs(f.numerator))*bound<2**63:
            left=a*f.denominator;right=b*f.numerator
            if np.count_nonzero(left<right)<=k<np.count_nonzero(left<=right):return f
        return sorted(F(int(i),int(j)) for i,j in zip(a,b))[k]
    bands=[];binary=[]
    for num in (1,39):
        x=(N-1)*num
        index,r=divmod(x,40)
        low,high=order(index),order(index+1)
        bands.append(((40-r)*low+r*high)/40)
        # Verify binary64 at its own representable interpolation coordinate.
        position=(num/40.)*(N-1)
        assert int(position)==index
        d=position-index
        step=float(high)-float(low)
        binary.append(float(low)+step*d if d<.5 else float(high)-step*(1.-d))
    assert np.array_equal(np.quantile(a/b,[.025,.975],method='linear'),np.array(binary))
    return dict(point=str(point),low=str(bands[0]),high=str(bands[1]),
                pos=int((a>0).sum()),zero=int((a==0).sum()),neg=int((a<0).sum()))
def summary(y,refs):
    margins={n:intervals(p) for n,p in y.items()}
    passes={k:int(arr[1:].sum()) for k,arr in checks(y).items()}
    compared={}
    for label,reference in refs.items():
        compared[label]={n:intervals(difference(p,reference[n])) for n,p in y.items()}
    return dict(metrics=margins,passes=passes,paired=compared)
def selftest():
    v=[1,1,2,0,1,1,2,0,0,2,3,0,29,7,35,13,13,6,8,14,2,1,1,4,3]
    y=pairs([v])
    table=list(targets(v))
    assert {k:bool(t[0]) for k,t in checks(y).items()}==aggregate(v)
    assert all(r['passed'] for r in table if r['rule'] in ('M2','M3','M4','M5','M6'))
    rv=np.array([[k%67,67] for k in range(N+1)],np.int64)
    assert intervals(rv)['low']==str(F(1,67))
    assert intervals(difference(rv,rv))['high']=='0'
if __name__=='__main__':selftest()
