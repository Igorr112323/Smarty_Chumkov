"""XGJ. Compact subword background and conditional novelty scores."""
import math,itertools,re,zlib
from . import xgd64 as d
z=d.z;xm=d.xm;xx=d.xx
REG=48.
ALPHA=(.25,.50,1.)
MOVE=(-.05,-.025,0.,.025,.05)
BINS=4096
CTRL=(1,2,2,0,2,1,1)
avg=xm._mean
def menu64():
    return [(-1,j,0,0,0,0) for j in range(5)]+list(itertools.product(range(3),range(3),
          range(5),range(3),range(5),range(2)))+[(p,h,-1,0,2,1) for p in range(3) for h in range(3)]
def codes(text):
    seq=[]
    for word in re.findall(r'[а-я]{3,}|[a-z]{3,}',text.lower().replace('ё','е')):
        s='^'+word+'$'
        seq.extend(zlib.crc32(s[i:i+3].encode())&4095 for i in range(len(word)))
    return tuple(seq)
def source_codes(doc):
    return set(codes(xm.clean_document(doc)))
def _query(pair,tables):
    b,words=pair
    slots=[codes(r[0]) for r in words]
    return [tuple(sum(row[k] for k in items)/(len(items)*den) if items else 0. for items in slots)
           for row,den in zip(tables,(31,64),strict=True)]
def _summary(values,pair,state,g):
    b,tok=pair
    n=len(values);a=avg(values);m=max(1,n//3)
    var=math.sqrt(max(0.,avg([t*t for t in values])-a*a))
    missing=[not q[5] for q in b['lm']]
    doc=avg([v for v,f in zip(values,missing) if not f])
    fresh=avg([v for v,f in zip(values,missing) if f])
    claim=avg([v for v,f,t in zip(values,missing,tok) if f and (t[3] or t[4] or t[5])])
    product=[v*f for v,f in zip(values,missing)]
    portion=[avg(product[max(0,i-2):i+3]) for i in range(n)]
    local=[avg(values[i:j]) for i,j,*_ in state[0]]
    out=(a,min(values),max(values),var,doc,fresh,fresh-doc,claim,avg(product),min(portion),max(portion),
         avg(values[:m]),avg(values[-m:]),min(local),max(local),a*(g-.7))
    return tuple(map(xm._round,out))
def inputs(sample,pair,tables,g):
    u,v=_query(pair,tables)
    x=_summary(u,pair,sample[0],g)
    y=_summary(v,pair,sample[0],g)
    return (x,y,x+y),(u,v)
def estimate(features,model):
    mu,scale,coeffs=model
    x=[max(-3.,min(3.,(a-b)*s/1048576.)) for a,b,s in zip(features,mu,scale,strict=True)]
    e,t,j=(math.fsum(a*b for a,b in zip(x,w,strict=True))/4096. for w in coeffs)
    mix=(e+t+j)/3.
    return tuple(min(.16,max(-.16,t/9.)) for t in (e,.5*(e+t),.5*(e+j),mix,min(mix,0.)))
def _variants(sample,pair,rec,on,model,vals):
    if not on:return ((),)*4
    order,spans=xx._options(sample[0],rec,((on,True),))
    if len(order[0])==1:return (on,)*4
    matrix=xx._risk_matrix(rec,spans)
    rank,heads=model['locator'][1]
    scores=xx.logits(rec,rank,heads[1])
    wide=[r[0] for r in rec[3]]
    def solve(logits):
        expect=xx._expected(logits,wide,-1.,matrix)
        return xx._decision((order,spans,{(1,1,0):expect}),(0,*z.XX_RECIPE[1:]))
    result=[solve(scores)]
    u,v=vals
    for k in range(3):
        t=[(not r[5])*((f if k!=1 else 0.)+(2*b if k!=0 else 0.)) for r,f,b in zip(pair[0]['lm'],u,v,strict=True)]
        mid=avg(t)
        logits=[v+max(-1.5,min(1.5,3.*(avg(t[l:h])-mid))) for v,(l,h,*_) in zip(scores,rec[2],strict=True)]
        result.append(solve(logits))
    assert all(result)
    return result
def _choose(i,g,raw,code,head):
    previous,w,off,on,possible,ae=raw
    if i==0 or not possible:return g>=.70
    initial=previous>=.70
    sign=-1 if initial else 1
    key=z.vector(1,code,(),g,w)
    shift=z._offset(key,sign,head)
    p=1./(1.+math.exp(-z.mf.clip(math.log(13./27.)+9.*(g-.70),6.)))
    item=(initial,True,sign,(sign*(2.*p-.65),sign*(p-1.),0.,0.,0.),shift)
    if i==1:return d._take(initial,True,d._value(item,.25,w)[2],2,0)
    return z.choose(item,CTRL)
def _profile(a,pair,e,record,op,coding,model):
    sample=xm.sample64(a,pair,e,model)
    raw=z.observed(sample,pair[0]['coords'],op,model)
    g,w,off,on,possible,ae=raw
    features,values=inputs(sample,pair,model['tables'],g)
    shifts=tuple(estimate(x,h) for x,h in zip(features,model['letters'],strict=True))
    options=_variants(sample,pair,record,on,model,values)
    v=options[0]
    head=model['xz'][1]
    xa,xd,xe=(_choose(k,g,raw,coding,head) for k in range(3))
    basic=(v if xa else off,v if xa else (), (v if xa else ae) if xd else (), v if xe else off,v if xe else ())
    return basic,raw,coding,head,shifts,options
def prep64(doc,answer):
    return z.prep64(doc,answer),z.code.evidence(doc,answer)
def generate64(answer,storage,model):
    (blocks,op,records),code=storage
    return [_profile(answer,pair,e,r,op,code,model) for (pair,e),r in zip(blocks,records,strict=True)],op
def decide_one(profile,recipe):
    i,k,j,u,h,b=recipe
    controls,raw,code,head,shifts,options=profile
    if i<0:return controls[k]
    g=raw[0]+MOVE[h]+(0. if j<0 else ALPHA[u]*shifts[k][j])
    if not _choose(i,g,raw,code,head):return ()
    if i==1 and raw[0]<.70:return raw[-1]
    return options[k+1 if b else 0]
def decide64(profiles,op,recipe):
    return xm.sem_apply(sum((decide_one(p,recipe) for p in profiles),()),op)
def infer64(doc,answer,model):
    profiles,op=generate64(answer,prep64(doc,answer),model)
    return decide64(profiles,op,model['recipe'])
