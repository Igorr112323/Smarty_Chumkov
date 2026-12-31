"""XGA. Within-document evidence substitution and class likelihoods, stdlib."""
import math
from . import xx64 as xx
xp=xx.xp
xm=xx.xm
GATES=(12,15)
CUTS=xp.CUTS
MODES=((0,0.),)+tuple((k,a) for k in (1,2,3) for a in (.5,1.))
_X=(2,1,1,0,1,1,2)
def _use(t):
    return bool(t[1] and (t[3] or t[4] or t[5]))

def _index(doc):
    cache={}
    items=(xx.ground._norm(m.group(),cache) for m in xx.ground._TOK.finditer(doc))
    seq=[t[1] for t in items if _use(t)]
    keep=set(seq)
    caps={}
    for right,key in enumerate(seq):
        for left in range(max(0,right-5),right):
            edges=caps.setdefault((seq[left],key),set())
            for i in range(left+1,right):
                edges.add(seq[i])
    return len(seq),keep,caps

def _line(a,pair,src):
    b,words=pair
    total,keep,caps=src
    bounds=b['bounds']
    begins={p[0] for p in bounds}
    events=[(i,t) for i,t in enumerate(words) if _use(t)]
    n=len(events)
    names=[t[1] for i,t in events if t[4] or t[5] and i not in begins]
    tokens=[t[1] for i,t in events]
    miss=[t not in keep for t in tokens]
    number=sum(t[4] for t in words)
    single=(number<=2 and any(not v for v in miss))
    edge=sum((left,right) not in caps for left,right in zip(tokens,tokens[1:]))
    hit=wrong=isolated=0
    for i in range(1,n-1):
        seen=caps.get((tokens[i-1],tokens[i+1]))
        if seen is not None:
            if tokens[i] in seen:hit+=1
            else:wrong+=1
        if miss[i] and not miss[i-1] and not miss[i+1]:isolated+=1
    r=max(1,n//3)
    slope=xm._mean(miss[-r:])-xm._mean(miss[:r])
    loc=[]
    for l,h,*_ in bounds:
        loc.append(xm._mean([t[1] not in keep for t in words[l:h] if _use(t)]))
    expr,listing,_,also=xm.style.style(a[bounds[0][2]:bounds[-1][3]+1])[:4]
    vals=(math.log1p(n),math.log1p(total),math.log1p(len(bounds)),xm._mean(miss),
        xm._mean([t not in keep for t in names]),edge/max(1,n-1),xm._longest(miss)/max(1,n),
        isolated/max(1,sum(miss)),wrong/max(1,n-2),hit/max(1,n-2),wrong/max(1,wrong+hit),
        slope,abs(slope),max(loc)-min(loc),number/len(words),expr or listing or also)
    return tuple(map(xm._round,vals)),single

def prep64(doc,answer):
    blocks,op,rec=xx.prep64(doc,answer)
    idx=_index(xm.clean_document(doc))
    return blocks,op,rec,[_line(answer,pair,idx) for pair,_ in blocks]

def _features(a,pair,ev,model,seen):
    sample=xm.sample64(a,pair,ev,model)
    score=xm._round(sample[1])
    cov=xm._round(sample[0][1][0])
    vals=seen[0]
    return sample,(score,*vals[:3],cov,*vals[3:])

def _densities(inputs,h):
    mean,scale,cls,frac,prior=h
    u=[max(-3.,min(3.,(t-x)*s)) for t,x,s in zip(inputs,mean,scale,strict=True)]
    values=[]
    for origin,tri,b in cls:
        x=[i-j for i,j in zip(u,origin,strict=True)]
        z=math.fsum(math.fsum(t*y for t,y in zip(col,x))**2 for col in tri)
        values.append(b-z*.5)
    return values

def _odds(logits,head):
    y=max(logits)
    s=[math.exp(max(-220.,q-y)) for q in logits]
    e=math.log(s[1]+s[2])-math.log(s[0])
    p=math.fsum(v*t for v,t in zip(s,head[3],strict=True))/math.fsum(s)
    p=max(.01,min(.99,p))
    t=math.log(p/(1.-p))
    w=max(-2.,min(2.,logits[2]-logits[1]-head[4]))
    return (0.,e,t,(e+t)*.5),w

def _step(sample,x,hd):
    logits=_densities(x,hd)
    z,w=_odds(logits,hd)
    b=max(-3.,min(3.,9.*(sample[1]-.70)-.55))
    return (0.,)+tuple(scale*max(-.15,min(.15,(z[k]-b)/9.)) for k,scale in MODES[1:]),w

def _negative(sample,single,off):
    events=sample[0][5]
    ok=single and len(events)==1 and events[0][3]>=2
    return (off,off if ok else (),())

def _actions(sample,rec,model,changes):
    state,_,x=sample
    off,on=xp._actions(sample,model,xp._eval(x,model['forest']['W']))
    base=(on[1],on[0],on[3])
    order,slots=xx._options(state,rec,tuple((t,True) for t in base))
    if len(order[2])==1:return off,tuple((*base,*(base[-1],)*3) for v in changes)
    mat=xx._risk_matrix(rec,slots)
    whole=[t[0] for t in rec[3]]
    rank,heads=model['locator'][1]
    raw=xx.logits(rec,rank,heads[1])
    def region(delta):
        scores=xx._expected(raw,whole,-1.+delta,mat)
        return xx._decision((order,slots,{(1,1,0):scores}),_X)
    start=region(0.)
    return off,tuple((*base,start,region(.5*t),region(t)) for t in changes)

def profile64(sample,x,rec,single,model):
    g=xm.gate64(sample,model)
    steps=[_step(sample,x,hd) for hd in model['qda']]
    off,options=_actions(sample,rec,model,[w for step,w in steps])
    negative=_negative(sample,single,off)
    return tuple((tuple(tuple(g[j]+z for z in d) for j in GATES),negative,on)
                 for (d,_),on in zip(steps,options,strict=True))

def generate64(answer,storage,model):
    blocks,op,rec,extras=storage
    return [profile64(*_features(answer,pair,ev,model,data),r,data[1],model)
            for (pair,ev),r,data in zip(blocks,rec,extras,strict=True)],op

def decide64(profiles,op,recipe):
    h,g,u,cut,p,mode=recipe
    ix=GATES.index(g)
    branch=[profile[h] for profile in profiles]
    return xm.sem_apply(sum((on[mode] if z[ix][u]>=cut else off[p] for z,off,on in branch),()),op)

def _one(sample,x,rec,single,model):
    h,g,u,cut,p,mode=model['recipe']
    gate=xm.gate64(sample,model)[g]
    width=0.
    if u or mode>=4:
        add,width=_step(sample,x,model['qda'][h])
        gate+=add[u]
    if gate<cut:
        off=tuple(xm.cost.action(sample[0],1,1,False))
        return _negative(sample,single,off)[p]
    return _actions(sample,rec,model,[width])[1][0][mode]

def infer64(doc,answer,model):
    if len(doc)>65536 or len(answer)>4096:raise ValueError('Shared E2 long path required')
    blocks,op,recs,extra=prep64(doc,answer)
    if op[0]=='clear':return ()
    parts=(_one(*_features(answer,pair,ev,model,x),r,x[1],model)
           for (pair,ev),r,x in zip(blocks,recs,extra,strict=True))
    return xm.sem_apply(sum(parts,()),op)
