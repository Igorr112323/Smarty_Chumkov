"""Learn matchability, expected token benefit and coverage on the same interval."""
import math,re
from .pivot_features import context,profile,terms,claims
from .claim_policy import overlap
from .protocol_candidates import candidate_spans
from .pivot_blend import estimates
from .pivot_fact import detect

def grid(a):
    n=len(a)
    if not n:return []
    rows=claims(a)[:36]
    options={(l,h) for l,h,_ in candidate_spans(a)[:120]}
    options.add((0,n-1))
    for i,(l,_,_) in enumerate(rows):
        for _,h,_ in rows[i:i+4]:
            if h-l>=8:options.add((l,h))
        options.update(((0,rows[i][1]),(l,n-1)))
    words=list(re.finditer(r'\S+',a))
    for frac in (.52,.66,.8):
        for shift in (0,.5,1):
            start=(1-frac)*n*shift;end=start+frac*n
            if not words:continue
            l=next((m.start() for m in reversed(words) if m.start()<=start),words[0].start())
            h=next((m.end()-1 for m in words if m.end()>=end),words[-1].end()-1)
            options.add((l,h))
    return sorted((l,h) for l,h in options if 0<=l<=h<n)

def vector(a,d,parts,lm):
    n=len(a)
    doc=context(d)
    words=[(m.start(),m.end(),v) for m in re.finditer(r'\w+',a) for v in terms(m[0])]
    sent=[set(terms(t)) for _,_,t in claims(d)]
    def info(t):
        if not t:return [0.]*10
        u=[v for _,_,v in t]
        novel=[v for v in u if v not in doc[1]]
        pair=list(zip(u,u[1:]))
        near=sum(x in doc[2] for x in pair)
        hb=sum(x in doc[3] for x in pair)
        den=len(u)
        top=max((len(set(u)&s) for s in sent),default=0)
        run=gap=0
        for v in u:
            gap=gap+1 if v not in doc[1] else 0
            run=max(run,gap)
        return [math.log1p(den),len(novel)/den,near/den,hb/den,top/den,run,run/den,len(set(novel))/den,
            sum(v in doc[1] and len(doc[1][v])==1 for v in u)/den,len(set(u))/den]
    overall=info(words)
    start={l for l,h,_ in parts};end={h for l,h,_ in parts}
    for l,h in grid(a):
        t=a[l:h+1];size=len(t)/n
        xo=profile(t,doc,lm)
        whole=info([w for w in words if l<=w[0]<=h])
        before=info([w for w in words if w[0]<l]);after=info([w for w in words if w[0]>h])
        support=[max((v['nli'][j] for u,w,v in parts if min(h,w)>=max(l,u)),default=0) for j in range(6)]
        f=[l/n,(n-h-1)/n,size,size>=.5,size>.95,l==0,h==n-1,l in start,h in end,
           t[-1] in '.?!',len(t),n,t.count('\n'),t.count(','),t.count('.'),t[0].isupper()]
        for more in [whole,before,after,overall,[z-v for z,v in zip(whole,overall)],xo['phrase'],xo['lm'],xo['bind'],support]:
            f.extend(more)
        yield (l,h),f
def predict_features(X,tree):
    idx=0
    while len(tree[idx])==4:
        j,t,left,right=tree[idx];idx=left if X[j]<=t else right
    return tree[idx]

def estimate(a,d,parts,lm,trees):
    out=[]
    for lr,features in vector(a,d,parts,lm):
        scores=list(zip(*(predict_features(features,tree) for tree in trees)))
        out.append([lr,[sum(s)/len(s) for s in scores]])
    return out

def proposals(e,regions,forced):
    if forced:return None
    old=e.local('overall',True) if e.p['active'] else e.p['base']
    original=old[0] if old else (0,len(e.a)-1)
    if not regions:return None
    z=estimates(e)
    result={}
    for key,bonus in [('hit',0),('gain',.14),('token',.36)]:
        def objective(r):
            a,b,c=r[1]
            return a+bonus*(2*b-.5*lenpart(r[0]))+.025*c
        def lenpart(lr):return (lr[1]-lr[0]+1)/len(e.a)
        ranked=sorted(regions,key=objective,reverse=True)
        lr,sc=ranked[0]
        for cut,choose in [('native',lr),('original',original),('hybrid',lr if sc[0]>.32 or overlap(lr,original)>=.5 else original)]:
            margin=sc[0]-.225
            base=e.p['margin'] if e.p['active'] else (.25 if e.p['base'] else -.4)
            score=z.get('median',base)
            for how,q in [('solo',margin),('half',.5*margin+.5*score),('vote',.7*margin+.3*score),
                          ('proof',.35*margin+.65*base)]:
                result[key+'-'+cut+'-'+how]=[q,choose]
    return result
def output(e,regions,forced,cfg):
    if forced:return forced
    offers=proposals(e,regions,None)
    if not offers:return e.p['base']
    q,lr=offers[cfg['key']]
    if cfg.get('fixed_count'):return [lr] if e.p['base'] else []
    return [lr] if q>=cfg['cut'] else []
