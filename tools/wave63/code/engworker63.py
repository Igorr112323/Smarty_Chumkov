"""Development-only synthetic load, without any external fixture or acceptance data."""
import sys,os,hashlib,json,re,math,time
from pathlib import Path
sys.path.insert(0,os.getcwd())
def run(n,q,kind,rep):
    from spanver.module import verify as _previous
    def text(length,p):
        t=[]
        for j in range(length//30+1):
            z='Операция с разрешением на обработку №%d прошла проверку на уровне %d, следующая часть ждёт решения. '%(j,7*j+p)
            t.append(z)
        return ''.join(t)[:length]
    a=text(n,0)
    d=text(q,int(kind=='changes'))
    assert len(a)==n and len(d)==q
    start=time.perf_counter()
    from spanver.product import verify,iter_tokens
    result=verify(a,d)
    cold=time.perf_counter()-start
    warm=[]
    x=result['meta']
    assert x['tokens']==len(a.split())
    assert len(x['token_feature_means'])==5 and x['ai_share_validation_accepted']
    for _ in range(rep):
        start=time.perf_counter()
        resp=verify(a,d)
        warm.append(time.perf_counter()-start)
        assert result['spans']==resp['spans'] and resp['ai_share']==result['ai_share']
    if n<6000:
        v=list(iter_tokens(a,d))
        assert len(v)==x['tokens']
        assert all(len(t['features'])==5 and all(math.isfinite(y) for y in t['features']) and 0<=t['risk']<=1 for t in v)
        assert [a[t['start']:t['end']+1] for t in v]==a.split()
        assert abs(sum(t['risk'] for t in v)/len(v)-x['mean_token_risk'])<1e-9
        if a in d:assert not result['spans']
    print(json.dumps(dict(n=n,q=q,kind=kind,name=x['method'],tokens=x['tokens'],path=x['path'],
           cold=cold,warm=warm,python=sys.version.split()[0])))
if __name__=='__main__':run(int(sys.argv[1]),int(sys.argv[2]),sys.argv[3],int(sys.argv[4]))
