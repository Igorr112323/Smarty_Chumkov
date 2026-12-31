"""Compare registered synthetic numerical matrices on standard input. Aggregate output only."""
import hashlib,json,math,sys
from pathlib import Path
def need(ok,msg):
    if not ok:raise ValueError(msg)
a,b=json.load(sys.stdin)
sources=[]
for abi,sample,sha in (('310',a,'e3f509cf50231821c4d61908d386ddc553396e77ad642e1254314f4819fdff9a'),
                       ('312',b,'ccafc1c8fb13e5d7b7e5c3cc16d2ae1d58185fac2f45fec3cb6ce52942ec47fb')):
    raw=Path('proof'+abi+'.json').read_bytes()
    need(hashlib.sha256(raw).hexdigest()==sha,'proof')
    signed=json.loads(raw)['interfaces']['shape']
    need(hashlib.sha256(json.dumps(sample,sort_keys=True,separators=(',',':'),allow_nan=False).encode()).hexdigest()==signed,'input')
    sources.append(signed)
def compare(x,y):
    need(type(x) is type(y),'type difference')
    if isinstance(x,list):
        need(len(x)==len(y),'dimensions')
        for p,q in zip(x,y):yield from compare(p,q)
    else:
        need(type(x) in (int,float) and math.isfinite(x) and math.isfinite(y),'numeric')
        yield abs(x-y)
gaps=list(compare(a,b))
print(json.dumps(dict(name='shape',case='near',verified_sources=sources,count=len(gaps),different=sum(x>0 for x in gaps),
                     max_abs=max(gaps),identical_structure=True),sort_keys=True,separators=(',',':')))
