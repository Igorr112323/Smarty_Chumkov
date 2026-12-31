"""Aggregate development errors. Decode only C portions of signed joint archives."""
from pathlib import Path
import re,sys,collections,math
D=Path(__file__).resolve().parent;W=D.parents[1]
sys.path.insert(0,str(W))
from flow64 import *
PLAN='98085299170a30fbd739eaa011e5c9c9a40ed792faa0e9b6d7d496fae7eff9c5'
DETECTORS={'xgd':'523','xz':'2901','xga':'159','xx':'1208'}
PIN={
 "xgd/results.json": "358e6da876de33321bb34ce7a84e860beabc28a03027f68b98eb272172509673",
 "xz/results.json": "52f3953087b1459e20165b5d4f9f23e5a3f36ca511cc9e4dfd6ed97271fe7c04",
 "xga/results.json": "a285873b78c07c4b49c2faa8b4d5e23cca45fe140423c63c31267be77a7859f1",
 "xx/results.json": "ac2c8addf5b37ac96d63ba95c48e85b7243804cb65609e3396312472141c58d5",
 "xgd/local/coords.json": "6caa51f57eca710727ce44564e5c2e1f9ca5034fbfde1417e83f171af5c40989",
 "xz/local/coords.json": "064e6c252a73bffb3f6df77e6b69b567534025f3a8bc9759649fa7a957d759f7",
 "xga/local/coords.json": "ca80e42ac96b678bb02a5e8e62a1716d861ce2ffb6881220001309eb9603c10e",
 "xx/local/coords.json": "9d20572b92d8c497918f18e1863ce4824e739b3b541520e2f9d7dff3c8bb34e0"
}
HEADER=re.compile(r'(?m)^[ \t]*##[ \t]+(?:[a-zA-Z]+-)?[0-9]+[ \t]*\r?(?:\n|$)')
def words(t):return set(re.findall(r'[^\W\d_]+',t.casefold().replace('ё','е')))
def decode(p,panel):
    raw=p.read_bytes()
    key=b'"'+panel.encode()+b'":'
    end=b',"'+panel[:-1].encode()+b'T":'
    assert raw.count(key)==raw.count(end)==1
    return json.loads(raw[raw.index(key)+len(key):raw.index(end)])
def summary(row):
    a=row['model_output']
    d=HEADER.sub('\n',row['document_text'])
    g=row['spans']
    count=len(re.findall(r'\S+',a))
    assert count
    sentences=[t for t in re.findall(r'[^.!?\n]+[.!?]*',a) if t.strip()]
    lex=words(a)
    u=F(len(lex-words(d)),len(lex) or 1)
    style=('clean' if not g else 'many' if len(g)>1 else
        'wide' if 2*(g[0]['end']-g[0]['start']+1)>=len(a) else 'local')
    return dict(style=style,length=str(sum(count>v for v in (20,40,80))),
         sentences='many' if len(sentences)>1 else 'single',novel=str(sum(u>v for v in (0,F(1,4),F(1,2)))))
def break_down(g,meta,preds,key,report):
    storage=collections.defaultdict(lambda:collections.defaultdict(collections.Counter))
    seq=preds[key];vsum=[0]*25
    assert digest(seq)==report['coords']
    for i,(r,p) in enumerate(zip(g,seq,strict=True)):
        v=list(map(int,contribution(r,tuple(map(tuple,p)))))
        assert len(v)==25
        vsum=[x+y for x,y in zip(vsum,v,strict=True)]
        size=len(r['spans'])
        assert v[8]+v[10]==size and v[8]+v[9]==len(p)
        detail=dict(n=1,gold=size,outputs=len(p),strict=v[8],upper=min(size,len(p)),
             fn_empty=0 if p else size,fn_loc=v[10] if p else 0,fp_clean=0 if size else len(p),
             fp_loc=v[9] if size else 0,
             **{prefix+suffix:value for prefix,x in [('t',12),('a',16)] for suffix,value in zip(['tp','fp','fn','tn'],v[x:x+4])})
        for group,cat in dict(meta[i],overall='all',votes=str(sum(bool(t[i]) for t in preds.values()))).items():
            storage[group][cat].update(detail)
    assert vsum==report['total']
    a=storage['overall']['all']
    for group,mapping in storage.items():
        for k,q in mapping.items():
            assert q['strict']+q['fn_empty']+q['fn_loc']==q['gold']
            assert q['strict']+q['fp_clean']+q['fp_loc']==q['outputs']
        assert all(sum(x[k] for x in mapping.values())==val for k,val in a.items())
    n=a['gold']+a['outputs']
    gaps={}
    for i,cut in zip([8,12,16],[F(11,20),F(29,50),F(13,20)]):
        y,fp,fn,_=vsum[i:i+4]
        den=y*2+fp+fn
        gaps[str(i)]=dict(value=str(F(2*y,den)),need=max(0,math.ceil(cut*den/2)-y),tp=y,den=den)
    assert a['n']==551 and a['gold']==213 and a['strict']==vsum[8]
    return dict(vector=vsum,marginal=gaps,groups=storage,oracle_limits=dict(best_reposition=str(F(2*a['upper'],n)),
                 remove_all_clean_fp=str(F(2*a['strict'],n-a['fp_clean']))))
def run():
    assert sha(D/'plan.md')==read(D/'registration.json')['plan']==PLAN
    for path,h in PIN.items():assert sha(W/path)==h
    prior=read(D/'start.json')
    assert prior['code']==sha(D/'sum64.py')=='f964b4ed8716e862c903cd5b594a672001747afebbffce2b4f203cc39c1b0511' and prior['pins']==PIN and prior['plan']==PLAN
    assert not (D/'complete.json').exists()
    assert sha(D/'resume64.py')=='c5fe3484901c7f957506d784d9795bf1ef578ea08db0413e06c5e32053f0de81'
    lock(D/'resume2.json',dict(prior=sha(D/'resume.json'),issue='Missing import math at math.ceil before reporting',utc=now(),code=sha(Path(__file__)),plan=PLAN,pins=PIN))
    g,_,_,_,_,_=source_train()
    meta=list(map(summary,g))
    panels={}
    for scope in ('v7.C','gkf.C'):
        pred={d:decode(W/d/'local/coords.json',scope)[j] for d,j in DETECTORS.items()}
        panels[scope]={}
        for d,j in DETECTORS.items():
            report=decode(W/d/'results.json',scope)[j]
            z=break_down(g,meta,pred,d,report)
            panels[scope][d]=z
            print(scope,d,z['oracle_limits'],[x['need'] for x in z['marginal'].values()],flush=True)
    for path,h in PIN.items():assert sha(W/path)==h
    log=dict(start=sha(D/'resume2.json'),protocol_version='1.0.0',methods=DETECTORS,panels=panels)
    print('Aggregate audit',write_json(D/'complete.json',log))
if __name__=='__main__':run()
