"""XGM. Estimate the linguistic role of each token using only answer and document."""
import math,itertools,re,collections
from . import xgj64 as j
xm=j.xm
z=j.z
xx=j.xx
avg=j.avg
ALPHA=(.35,.70,1.40)
MOVE=(-.02,0.,.02)
REG=j.REG
BINS=j.BINS
BASE=(1,2,1,1,2,0)
assert BASE==j.menu64()[799]
codes=j.codes
source_codes=j.source_codes
inputs=j.inputs
estimate=j.estimate
prep64=j.prep64
def menu64():
    return [(-1,k,0,0,0,0) for k in range(6)]+list(itertools.product(range(3),range(3),(0,1,3),range(3),range(3),range(3)))

_PRED=re.compile(r'(?i)(?:ет|ут|ют|ится|ется|ются|лись|лся|лась|уют|илась|алось|тал|тали|тся|ить|ать|нуть|ял|яла|яли|ала|ел|ыл|или|али)$')
_LINK=re.compile(r'^(?:это|эти|является|то|поскольку|помимо|включая|следует|так|поэтому|как|благодаря|например|однако|за|же|но|что|для|котор\w*)$')
def token_rows(answer,pair):
    b,words=pair
    n=len(words)
    c=b['coords'];raw=b['lm']
    cnt=collections.Counter(w[1] for w in words)
    miss=[not t[5] for t in raw]
    punct=sep=0
    rows=[]
    for i,((s,key,_,imp,num,cap),(l,h),m) in enumerate(zip(words,c,raw,strict=True)):
        before=answer[c[i-1][1]+1:l] if i else ''
        after=answer[h+1:c[i+1][0]] if i+1<n else ''
        if re.search(r'[.?!\n]',before):sep=i
        if re.search(r'[,;:—\n]',before):punct=i
        early=math.exp(-4.*i/n)
        bias=math.exp(-.14*i)
        wide=math.exp(-.35*(i-sep))
        unk=miss[i]
        important=bool(imp or num or cap)
        repeated=cnt[key]>1
        pred=bool(_PRED.search(s))
        link=bool(_LINK.match(s))
        ref=bool(xm.REF.fullmatch(s))
        compound=bool(m[6] or (i+1<n and raw[i+1][6]))
        copied=bool(m[7])
        around=avg(miss[max(0,i-2):i+3])
        f=(i/n,early,bias,wide,sep==0,punct==0,i==0,i==sep,i==punct,
           re.search(r'[:—,-]',after) is not None,min(1.,len(s)/10.),min(1.,len(key)/9.),
           int(bool(cap)),num,important,repeated,unk,m[5]==1,math.log1p(m[5]),compound,
           copied,around,pred,link,ref,early*important,early*unk,early*compound,early*repeated,
           bias*pred,bias*cap,around*important)
        assert len(f)==32
        rows.append(tuple(map(xm._round,f)))
    return rows
def latent(rows,head):
    mu,q,intercept,w=head
    def one(row):
        u=math.fsum(max(-3.,min(3.,(v-m)*s/1048576.))*a for v,m,s,a in zip(row,mu,q,w,strict=True))
        a=min(12.,max(-12.,(intercept+u)/4096.))
        return 1./(1.+math.exp(-a))
    return [one(row) for row in rows]
def describe(pair,bounds,g,uv,prob):
    b,words=pair
    lm=b['lm'];n=len(lm)
    missing=[not u[5] for u in lm]
    marks=[not r and (w[3] or w[4] or w[5]) for r,w in zip((v[5] for v in lm),words)]
    numerals=[v[4] for v in words]
    names=[v[5] and not v[4] for v in words]
    rare=[v[5]==1 for v in lm]
    bi=[bool(v[6]) for v in lm]
    imp=[t[3] or t[4] or t[5] for t in words]
    u,v=uv
    def pairmean(vals):
        qp=math.fsum(r*x for r,x in zip(prob,vals))
        return qp/(.2+total),(math.fsum(vals)-qp)/(.2+n-total)
    total=math.fsum(prob)
    act=[(1.-p)*m for m,p in zip(missing,prob)]
    def window(xs):
        return max(avg(xs[max(0,k-2):k+3]) for k in range(n))
    mid=max(1,n//3)
    local=[avg(act[l:h]) for l,h,*_ in bounds]
    early=avg(act[:mid])
    late=avg(act[-mid:])
    e,c=pairmean(missing);d1,d2=pairmean(marks)
    out=(total/n,max(prob),min(prob),avg([p*(1.-p) for p in prob]),avg(prob[:mid]),avg(prob[-mid:]),
         e,c,c-e,d1,d2,d2-d1,*pairmean(names),*pairmean(numerals),*pairmean(rare),
         *pairmean(bi),*pairmean(imp),early,late,window(act),min(local),max(local),
         max(local)-min(local),c*(g-.70),avg([a*r for a,r in zip(act,u)]),
         avg([a*r for a,r in zip(act,v)]),avg(act))
    assert len(out)==32
    return tuple(map(xm._round,out)),act
def qinput(answer,pair,state,head,g,vals):
    w=token_rows(answer,pair)
    learned=latent(w,head)
    plain=[math.exp(-4.*i/len(w)) for i in range(len(w))]
    x,u=describe(pair,state[0],g,vals,plain)
    y,v=describe(pair,state[0],g,vals,learned)
    return (x,y,x+y),(u,v)
def _variants(sample,record,on,model,vals):
    if not on:return ((),())
    order,spans=xx._options(sample[0],record,((on,True),))
    if len(order[0])==1:return (on,on)
    rank,heads=model['locator'][1]
    logits=xx.logits(record,rank,heads[1])
    whole=[row[0] for row in record[3]]
    matrix=xx._risk_matrix(record,spans)
    def change(t):
        mid=avg(t)
        adjusted=[v+max(-1.5,min(1.5,3.*(avg(t[l:h])-mid))) for v,(l,h,*_) in zip(logits,record[2],strict=True)]
        expected=xx._expected(adjusted,whole,xx.BROAD[0],matrix)
        a=xx._decision((order,spans,{(1,1,0):expected}),(0,*z.XX_RECIPE[1:]))
        if not a:raise ValueError('Empty hypothesis')
        return a
    return tuple(change(t) for t in vals)
def _profile(a,pair,e,record,op,coding,model):
    control=j._profile(a,pair,e,record,op,coding,model)
    basic,raw,coding,head,letters,options=control
    g=raw[0]
    sample=xm.sample64(a,pair,e,model)
    values=j._query(pair,model['tables'])
    v,terms=qinput(a,pair,sample[0],model['role'],g,values)
    delta=tuple(j.estimate(x,h) for x,h in zip(v,model['echo'],strict=True))
    variants=_variants(sample,record,raw[3],model,terms)
    return basic+(j.decide_one(control,BASE),),raw,coding,head,.5*letters[2][1],options[0],delta,variants
def generate64(answer,storage,model):
    (blocks,op,records),code=storage
    return [_profile(answer,pair,e,r,op,code,model) for (pair,e),r in zip(blocks,records,strict=True)],op
def decide_one(profile,recipe):
    base,k,jj,u,h,b=recipe
    controls,raw,code,head,first,option,delta,variants=profile
    if base<0:return controls[k]
    i=2 if base==2 else 1
    g=raw[0]+(first if base==0 else 0.)+ALPHA[u]*delta[k][jj]+MOVE[h]
    if not j._choose(i,g,raw,code,head):return raw[2] if i==2 else ()
    if b==0 and i==1 and raw[0]<.70:return raw[-1]
    if b==2:return variants[int(k>0)]
    return option
def decide64(profiles,op,recipe):
    return xm.sem_apply(sum((decide_one(p,recipe) for p in profiles),()),op)
def infer64(doc,answer,model):
    profiles,op=generate64(answer,prep64(doc,answer),model)
    return decide64(profiles,op,model['recipe'])
