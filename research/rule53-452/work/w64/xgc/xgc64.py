"""XGC. Degree-conditioned matching of lexical association graphs. Runtime: stdlib."""
import math
from . import xx64 as xx
xp=xx.xp
xm=xx.xm
GATES=(12,15)
CUTS=xp.CUTS
MODES=((0,0.),)+tuple((k,c) for k in range(1,5) for c in (.5,1.))
_FIXED=((2,1,1,0,1,1,2),(2,0,1,0,1,1,2),(2,1,1,0,2,2,2))

def _keys(words,fuzzy):
    return [w[1][:5] if fuzzy and not w[4] else w[1] for w in words if (w[3] or w[4]) and w[1]]

def _masks(seq,roots,n,radius):
    # Integer masks include all possible window centres in the actual sequence.
    bits=[0]*n
    stride=max(1,(len(seq)+2047)//2048)
    for i,k in enumerate(seq):
        j=roots.get(k)
        if j is not None:
            a=max(0,i-radius)//stride
            b=min(len(seq)-1,i+radius)//stride
            bits[j]|=((1<<(b-a+1))-1)<<a
    return tuple(bits)

def _pair(tokens,source,k):
    seq=_keys(tokens,k)
    rank=dict.fromkeys(seq)
    n=min(len(rank),64)
    roots={key:i*n//len(rank) for i,key in enumerate(rank)}
    return _masks(seq,roots,n,(2,5)[k]),_masks(source,roots,n,(3,12)[k])

def _matrix(bits):
    # Integer Dice, symmetric, main diagonal omitted.
    edges=[]
    degrees=[0]*len(bits)
    counts=[u.bit_count() for u in bits]
    for j,x in enumerate(bits):
        for i in range(j):
            den=counts[i]+counts[j]
            u=(8192*(bits[i]&x).bit_count()+den//2)//den if den else 0
            edges.append(u)
            degrees[i]+=u;degrees[j]+=u
    s=sum(edges)
    q=sum(v*v for v in edges)
    a=sum(v*v for v in degrees)-2*q
    return edges,degrees,s,(q,a,s*s-q-a)

def _moments(n,s,u,t,v):
    # Exact integer numerators of E, E2 and Var over the common denominator d.
    m=n*(n-1)//2
    if not m:return 0,0,0,1
    a=n*(n-1)*(n-2)
    b=m*(m-1)-a
    d=m*m*max(1,a)*max(1,b)
    one=s*t*(d//m)
    two=sum(x*y*(d//c) for x,y,c in zip(u,v,(m,a,b),strict=True) if c)
    return one,two,two-one*one//d,d

def _relation(left,right):
    n=len(left)
    if n<2:return (0.,)*12
    a,da,s,aa=_matrix(left)
    b,db,t,bb=_matrix(right)
    mean,_,var,d=_moments(n,s,aa,t,bb)
    local=[0]*n
    recovered=dot=k=0
    for j in range(n):
        for i in range(j):
            y=a[k]*b[k]
            dot+=y
            local[i]+=y
            local[j]+=y
            if b[k]:recovered+=a[k]
            k+=1
    z=(dot*d-mean)/math.sqrt(var*d) if var>0 else 0.
    scale=max(s,1)*4096
    values=[x/(max(1,c)*4096) for x,c in zip(local,da)]
    avg=math.fsum(values)/n
    sd=math.sqrt(math.fsum((x-avg)**2 for x in values)/n)
    degree=sum(min(x*t,y*s) for x,y in zip(da,db))/max(1,2*s*t)
    return (s/(4096*k),t/(4096*k),dot/scale,(dot*d-mean)/(d*scale),
            max(-6.,min(6.,z))/6.,recovered/max(1,s),degree,avg,sd,
            min(values),max(values),sum(x==0 for x in local)/n)

def _part(left,right):
    n=len(left)
    if n==0:return (0.,)*20
    a=_relation(left,right)
    keep=[i for i,v in enumerate(right) if v]
    b=a if len(keep)==n else _relation([left[i] for i in keep],[right[i] for i in keep])
    return (len(keep)/n,min(1.,n/24.),*a,b[2],b[3],b[4],b[5],b[8],b[11])

def _features(masks,r,n):
    vec=tuple(x for pair in masks for x in _part(*pair))
    length=max(-1.,min(1.,math.log2(n/40.)*.5))
    signal=max(-1.,min(1.,(r-.70)/.22))
    mixed=tuple(t*vec[i] for t in (length,signal) for i in (0,4,6,7,20,24,26,27))
    return tuple(map(xm._round,(*vec,*mixed)))

def prep64(doc,answer):
    blocks,op,records=xx.prep64(doc,answer)
    cache={}
    words=[xx.ground._norm(m.group(),cache) for m in xx.ground._TOK.finditer(xm.clean_document(doc))]
    source=(_keys(words,0),_keys(words,1))
    links=[tuple(_pair(pair[1],source[k],k) for k in (0,1)) for pair,e in blocks]
    return blocks,op,records,links

def _clip(r):return max(-3.,min(3.,9.*(r-.7)-.55))

def _delta(j,e,t):
    k,c=MODES[j]
    v=.5*(e+t)
    return c*max(-.16,min(.16,(0.,e,t,v,min(0.,v))[k]/9.))

def _moves(gates,features,head):
    e,t=[xm._logit(features,h) for h in head]
    additions=tuple(_delta(j,e,t) for j in range(len(MODES)))
    return tuple(tuple(gates[g]+v for v in additions) for g in GATES)

def _shapes(sample,rec,model,mode=None):
    state,r,x=sample
    width=xp._eval(x,model['forest']['W'])
    off,on=xp._actions(sample,model,width)
    base=(on[1],on[0],on[3])
    order,spans=xx._options(state,rec,tuple((t,True) for t in base))
    if len(order[2])==1:return off,(*base,*(base[2],)*3)
    matrix=xx._risk_matrix(rec,spans)
    whole=[t[0] for t in rec[3]]
    values={}
    picks=[]
    for j,recipe in enumerate(_FIXED,3):
        if mode is not None and j!=mode:picks.append(None);continue
        a=recipe[1]
        if (a,1,0) not in values:
            rank,heads=model['locator'][a]
            values[a,1,0]=xx._expected(xx.logits(rec,rank,heads[1]),whole,-1.,matrix)
        picks.append(xx._decision((order,spans,values),recipe))
    return off,(*base,*picks)

def generate64(answer,storage,model):
    blocks,op,records,links=storage
    profiles=[]
    for (pair,e),record,masks in zip(blocks,records,links,strict=True):
        sample=xm.sample64(answer,pair,e,model)
        f=_features(masks,sample[1],len(pair[1]))
        gates=xm.gate64(sample,model)
        off,on=_shapes(sample,record,model)
        profiles.append(tuple((_moves(gates,f,h),off,on) for h in model['graph']))
    return profiles,op

def decide64(profiles,op,recipe):
    j,g,v,cut,mode=recipe
    parts=[profile[j] for profile in profiles]
    pos=GATES.index(g)
    return xm.sem_apply(sum((on[mode] if risk[pos][v]>=cut else off for risk,off,on in parts),()),op)

def _choose(answer,pair,e,rec,masks,model):
    h,g,v,cut,mode=model['recipe']
    sample=xm.sample64(answer,pair,e,model)
    state,r,x=sample
    key,amount=xm.RANGES[g]
    active={k:xm._logit(x,model['heads'][k]) for k in xm.needed(g,0)}
    score=r+amount*xm._delta(key,active)
    if v:
        f=_features(masks,r,len(pair[1]))
        eout,tout=[xm._logit(f,w) for w in model['graph'][h]]
        score+=_delta(v,eout,tout)
    if score<cut:return tuple(xm.cost.action(state,1,1,False))
    return _shapes(sample,rec,model,mode)[1][mode]

def infer64(doc,answer,model):
    if len(doc)>65536 or len(answer)>4096:raise ValueError('Shared E2 long path required')
    blocks,op,records,links=prep64(doc,answer)
    if op[0]=='clear':return ()
    pieces=sum((_choose(answer,pair,e,rec,u,model)
                for (pair,e),rec,u in zip(blocks,records,links,strict=True)),())
    return xm.sem_apply(pieces,op)
