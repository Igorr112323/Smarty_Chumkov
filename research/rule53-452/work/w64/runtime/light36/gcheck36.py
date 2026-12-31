"""Isolated exact geometric and logit tests without timing or data dependencies."""
from pathlib import Path
import sys,math,json,random,struct,hashlib,subprocess
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import project36 as a
from project36 import b
from budget128 import task_limits,local_env
from geometry36 import _expected36,ratio
def inner():
    sys.path.insert(0,str(a.CORE['L36'].parent))
    from spanver import xx64 as xx,xm64 as xm
    rng=random.Random(633622)
    digest=hashlib.sha256()
    counts=dict(rows=0,distributions=0,full=0,inner=0,cuts=0,rejections=0,ratios=0)
    def add(row):
        v=struct.pack('<%dd'%len(row),*row)
        digest.update(v)
        return v
    def invalid():raise AssertionError('Unexpected use of reference on valid coordinates')
    for n in (1,2,3,6,11,19,50,132,256):
        coords=[]
        x=0
        for i in range(n):
            h=x+rng.randrange(3,10)
            coords.append((x,h))
            x=h+1+rng.randrange(1,6)
        candidates=sorted(set([0,n]+[int(n*i/9)for i in range(1,9)]))
        latent=[(i,j,coords[i][0],coords[j-1][1])for i in candidates for j in candidates if i<j]
        rec=coords,None,latent,None
        spans=[(),tuple(coords[:2]),*((((l,r),))for i,j,l,r in latent)]
        for l,h in coords:
            spans.extend([((l+1,h-1),),((l+1,h),),((l,h-1),),((h+1,h+1),)])
            counts['inner']+=1
            counts['cuts']+=2
        spans.extend([((x,x),),((0,x),)])
        for _ in range(100):
            l,h=sorted(rng.choices(range(-1,x+1),k=2))
            spans.append(((l,h),))
        matrix=xx._risk_matrix(rec,spans)
        for mode in range(3):
            flag=[(i%3==0)for i in range(len(latent))]
            scores=[0. if mode==0 else rng.uniform(-3,3) if mode==1 else rng.uniform(-1000,1000)for _ in latent]
            baseline=xx._expected(scores,flag,-1.,matrix)
            actual=_expected36(scores,flag,-1.,rec,spans,invalid)
            for left,right in zip(baseline,actual,strict=True):
                assert add(left)==add(right)
                counts['rows']+=1
            counts['distributions']+=1
        counts['full']+=len(latent)
        def fallback():return 'fallback'
        for bad in ((coords,None,[(0,n,-1,0)],None),([],None,[],None)):
            assert _expected36(scores,flag,-1.,bad,spans,fallback)=='fallback'
            counts['rejections']+=1
    for i in range(40):
        pair=[[rng.uniform(-5,5)for j in range(10)]for _ in range(2)]
        lm=[]
        for j in range(150):
            row=[rng.randrange(0,j+1)for k in range(5)]
            lm.append(row+[rng.randrange(0,x+1)for x in row]+[rng.random()])
        old=xm.du.ratio(lm,pair) if hasattr(xm,'du') else xm.cost.du.ratio(lm,pair)
        new=ratio(lm,pair)
        assert add(old)==add(new)
        counts['ratios']+=len(old)
    return dict(sha=digest.hexdigest(),counts=counts)
def main():
    a.check()
    if sys.argv[1]=='inner':print(json.dumps(inner()));return
    usage=task_limits()
    records={}
    for version,py in b.CPYTHONS.items():
        out=subprocess.run([str(py),'-I','-S','-B','-X','utf8',str(Path(__file__).resolve()),'inner'],capture_output=True,env=local_env(HERE/'scratch'),timeout=240)
        if out.returncode or out.stderr:raise RuntimeError(out.stderr.decode('utf8','replace')[-1200:])
        records[version]=json.loads(out.stdout)
        print(version,records[version],flush=True)
    target=HERE/sys.argv[1]/'geometry.json'
    b.write(target,b.receipt(dict(plan=a.PLAN,code=b.shafile(HERE/'geometry36.py'),probe=b.shafile(Path(__file__)),records=records,job=usage())))
    print(b.shafile(target))
if __name__=='__main__':main()
