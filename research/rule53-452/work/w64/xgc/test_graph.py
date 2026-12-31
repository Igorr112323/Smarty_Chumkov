"""Synthetic exact moment checks. Does not load training or confirmation data."""
from pathlib import Path
import itertools,math,hashlib,json,sys
D=Path(__file__).resolve().parent
assert __debug__ and sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode
sys.path.insert(0,str(D/'core'))
from spanver import xgc64 as rt
assert Path(rt.__file__).resolve()==D/'core/spanver/xgc64.py'
def direct(x,y):
    a,b=x.bit_count(),y.bit_count()
    return 0 if a+b==0 else math.floor(8192*(x&y).bit_count()/(a+b)+.5)
def validate(left,right):
    n=len(left)
    assert len(right)==n
    u,du,s,tri=rt._matrix(left)
    v,dv,t,other=rt._matrix(right)
    a,b,c,d=rt._moments(n,s,tri,t,other)
    assert a>=0 and b>=0 and c>=0 and d>0
    assert sum(du)==2*s and sum(dv)==2*t
    pairs=list(itertools.combinations(range(n),2))
    refs=[direct(left[i],left[j]) for i,j in pairs]
    sums=[]
    for p in itertools.permutations(right):
        score=sum(x*direct(p[i],p[j]) for (i,j),x in zip(pairs,refs))
        sums.append(score)
    count=math.factorial(n)
    assert len(sums)==count and sums[0]==sum(x*y for x,y in zip(u,v))
    total=sum(sums);square=sum(z*z for z in sums)
    assert total*d==count*a and square*d==count*b
    assert (square*count-total*total)*d==c*count*count
    assert all(math.isfinite(z) for z in rt._relation(left,right))
    return count,int(c>0)
def main():
    seen=graphs=nonzero=0
    for n in range(8):
        x=[(19*i+17*i*i+53)%257 for i in range(n)]
        y=[(7*i*i+41*i+29)%127 if i!=2 else 0 for i in range(n)]
        for l,r in [(x,y),(x,x[::-1]),([31]*n,y),(x,[0]*n)]:
            count,nz=validate(l,r);seen+=count;nonzero+=nz;graphs+=1
    covers=[]
    for n in (0,1,3,65,95,512,2050,10000):
        seq=[(str(i),str(i),0,True,False,False) for i in range(n)]
        a,b=rt._pair(seq,rt._keys(seq,0),0)
        assert len(a)==len(b)==min(n,64)
        for radius,observed in ((2,a),(3,b)):
            ref=[0]*min(n,64)
            for i in range(n):
                for j in range(max(0,i-radius),min(n,i+radius+1)):
                    ref[i*len(ref)//n]|=1<<(j//max(1,(n+2047)//2048))
            assert tuple(ref)==observed
        assert all(v and v.bit_length()<=2048 for v in a+b)
        if n:
            expected=(n-1)//max(1,(n+2047)//2048)+1
            assert b[-1].bit_length()==a[-1].bit_length()==expected
        feat=rt._features(((a,b),(a,b)),.7,n or 1)
        assert len(feat)==56
        if not n:assert not any(feat)
        covers.append(feat)
    assert not any(t in sys.modules for t in ('numpy','scipy','sklearn','torch'))
    print(json.dumps(dict(python=sys.version.split()[0],graphs=graphs,permutations=seen,nonzero=nonzero,
             features=hashlib.sha256(json.dumps(covers).encode()).hexdigest())))
if __name__=='__main__':main()
