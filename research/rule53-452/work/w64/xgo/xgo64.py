"""XGO. Small token convolution and multi-task pooled decision. Standard library."""
from . import xgj64 as j
import math,itertools,re,collections
z=j.z
xm=j.xm
xx=j.xx
avg=j.avg
BASE=(1,2,1,1,2,0)
assert BASE==j.menu64()[799]
REG=j.REG
BINS=j.BINS
ALPHA=(.35,.70,1.40)
MOVE=(-.02,0.,.02)
prep64=j.prep64
codes=j.codes
source_codes=j.source_codes
inputs=j.inputs
estimate=j.estimate
def menu64():
    return [(-1,i,0,0,0,0) for i in range(6)]+list(itertools.product(range(3),range(4),range(3),range(3),range(3),range(3)))

_TAIL=re.compile(r'[.,:;?!—\-–](?:["»)]*)$')
_NEG=frozenset(('без','не','нет','ни','никто','никогда','никакой','никому','ничто','ничего','лишь','только'))
def channels(pair,bounds,theta):
    b,words=pair
    n=len(words);cnt=collections.Counter(t[1] for t in words)
    lm=b['lm'];fresh=[not x[5] for x in lm]
    phrase={}
    for l,h,*_ in bounds:
        m=avg(fresh[l:h])
        for i in range(l,h):phrase[i]=(m,i==l,i==h-1)
    out=[]
    for i,(w,r,t) in enumerate(zip(words,lm,xx.ground.channels(lm,theta),strict=True)):
        raw,key,_,imp,num,cap=w
        a,b1,c,d,e=t
        rr,s,f=phrase.get(i,(0.,False,False))
        x=(1.,a,b1,c,min(1.,d/14.),e,
           min(1.,math.log1p(r[5])/3.),bool(r[5]),bool(r[6]),bool(r[7]),fresh[i] and bool(imp),
           bool(cap and not s),bool(num),bool(cap),cnt[key]>1,min(1.,len(raw)/10.),
           i/n,2*i>=n,s,f,bool(_TAIL.search(raw)),key in _NEG or raw in _NEG,rr,fresh[i]-rr)
        assert len(x)==24
        out.append(tuple(int(round(4096.*v)) for v in x))
    return out
def _mapseq(x,ws):
    return tuple(math.tanh(math.fsum(a*b for a,b in zip(x,k,strict=True))/4096.) for k in ws)
def apply_head(xs,head):
    W,H,L,P=head
    u=[_mapseq((tuple(a/4096. for a in row)),W) for row in xs]
    if len(H[0])==19:
        z=(0.,)*6
        w=[_mapseq((1.,)+left+here+right,H) for left,here,right in zip([z]+u,u,u[1:]+[z])]
    else:
        assert len(H[0])==7
        w=[_mapseq((1.,)+v,H) for v in u]
    def project(x,weights):
        # Return the integer nearest to the logit times 4096.
        return int(round(math.fsum(a*b for a,b in zip(x,weights,strict=True))))
    cols=list(zip(*w,strict=True))
    pooled=(1.,*(avg(v) for v in cols),*(.5*math.log(avg([math.exp(2.*t) for t in v])) for v in cols))
    y=[project(pooled,row) for row in P]
    local=[project((1.,)+v,L[0]) for v in w]
    return y,local
def delta64(y):
    a,b,c=y
    return tuple(max(-.16,min(.16,v/(4096.*9.))) for v in (a,.5*(a+b),(a+b+c)/3.))
def alternative(sample,record,on,model,local):
    if not on:return ()
    order,spans=xx._options(sample[0],record,((on,True),))
    if len(order[0])==1:return on
    rank,heads=model['locator'][1]
    logits=xx.logits(record,rank,heads[1])
    wide=[row[0] for row in record[3]]
    matrix=xx._risk_matrix(record,spans)
    mid=avg(local)
    adjust=[v+max(-1.5,min(1.5,1.5*(avg(local[l:h])-mid)/4096.)) for v,(l,h,*_) in zip(logits,record[2],strict=True)]
    expect=xx._expected(adjust,wide,xx.BROAD[0],matrix)
    result=xx._decision((order,spans,{(1,1,0):expect}),(0,*z.XX_RECIPE[1:]))
    if not result:raise ValueError('Empty active decision')
    return result
def _profile(a,pair,e,record,op,coding,model,only=None):
    control=j._profile(a,pair,e,record,op,coding,model)
    basic,raw,code,head,shifts,options=control
    sample=xm.sample64(a,pair,e,model)
    x=channels(pair,sample[0][0],model['theta'])
    moves={};variants={}
    for i,p in enumerate(model['conv']):
        if only is not None and i!=only:continue
        y,loc=apply_head(x,p)
        moves[i]=delta64(y)
        variants[i]=alternative(sample,record,raw[3],model,loc)
    return basic+(j.decide_one(control,BASE),),raw,code,head,.5*shifts[2][1],options[0],moves,variants
def generate64(answer,storage,model,only=None):
    (blocks,op,records),code=storage
    return [_profile(answer,pair,e,r,op,code,model,only) for (pair,e),r in zip(blocks,records,strict=True)],op
def decide_one(profile,recipe):
    a,k,jj,u,h,b=recipe
    controls,raw,code,head,first,option,delta,variants=profile
    if a<0:return controls[k]
    i=2 if a==2 else 1
    g=raw[0]+(first if a==0 else 0.)+ALPHA[u]*delta[k][jj]+MOVE[h]
    if not j._choose(i,g,raw,code,head):return raw[2] if i==2 else ()
    if b==0 and i==1 and raw[0]<.70:return raw[-1]
    return variants[k] if b==2 else option
def decide64(profiles,op,recipe):
    return xm.sem_apply(sum((decide_one(p,recipe) for p in profiles),()),op)
def infer64(doc,answer,model):
    rec=model['recipe']
    profiles,op=generate64(answer,prep64(doc,answer),model,-1 if rec[0]<0 else rec[1])
    return decide64(profiles,op,rec)
