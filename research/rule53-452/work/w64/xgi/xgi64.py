"""XGI. Structural margin over the empty, original and replaced intervals. Stdlib."""
import itertools,math
from . import xz64 as z,cuts64 as cuts
xx=z.xx
xm=z.xm
CHOSEN=(1,2,2,0,2,1,1)
SCALE=4096
ALPHA=(.15,.35,.70,1.15)
SHIFT=(-.1,0.,.1)
COST=(0.,.1,.25)
MOVE=(0.,.08,None)
RANGE=(2,6,4,3,3,3,4)
def menu64():
    return [(-1,i,0,0,0,0,0) for i in range(5)]+list(itertools.product(*map(range,RANGE)))

def needxz(recipe):
    return recipe is None or (recipe[1]>=2 if recipe[0]<0 else recipe[0]==1)
def compact(model,recipe):
    out={k:model[k] for k in ('theta','conditional','whole','hist')}
    rank,heads=model['locator'][1]
    out.update(recipe=recipe,heads={j:model['heads'][j] for j in xm.needed(12,0)},
               xx=(rank,heads[1]),forest={'W':model['forest']['W']})
    if needxz(recipe):out['switch']=model['xz'][1]
    if recipe[0]>=0:out['joint']={str(recipe[1]):model['joint'][str(recipe[1])]}
    return out

def marked(doc,answer,base):
    ref=cuts.source(xm.clean_document(doc))
    return [cuts.observe(answer,pair,r,ref) for (pair,e),r in zip(base[0],base[2],strict=True)]
def prep64(doc,answer,recipe=None):
    base=z.prep64(doc,answer)
    coding=z.code.evidence(doc,answer) if needxz(recipe) else None
    proof=marked(doc,answer,base) if recipe is None or recipe[0]>=0 else [None]*len(base[0])
    return base,coding,proof

def facts(sample,rec,model,op):
    g,w,off,xp,possible,ae=z.observed(sample,rec[0],op,model)
    h=z.localize(sample,rec,model,xp)
    assert bool(h)==bool(xp)
    return g,w,off,xp,possible,ae,h

def legacy(state,code,model):
    g,w,off,xp,possible,ae,h=state
    old=g>=.70
    result=h if old else ()
    if code is None:return (h if old else off,result,None,None,None)
    head=model['switch'] if 'switch' in model else model['xz'][1]
    item=z.compute(g,1,w,code,(),head,possible)
    chosen=z.choose(item,CHOSEN)
    # XGD-523 uses the delta plus candidate, token and answer adjustments.
    _,_,sign,prior,update=item
    v,f,t,a,j=(sign*(x+.25*u) for x,u in zip(prior,update,strict=True))
    value=v+.1*f+.1*t+.2*a+.1*j
    gd=old if not possible else (value>=-.08 if old else value>0.)
    return (h if old else off,result,h if chosen else off,(h if old else ae) if gd else (),h if chosen else ())

def proposals(sample,f,rec,op,proof):
    g,w,off,xp,possible,ae,h=f
    if len(h)!=1 or op[0] in ('clear','add'):return ()
    state=sample[0]
    if state[1][1] or state[1][2]:return ()
    coords=rec[0]
    found=[h]
    def add(raw):
        if not raw:return
        candidate=tuple(xm.proof.agree(raw,state[1],state[5],2))
        if len(candidate)==1 and candidate not in found:
            l,r=candidate[0]
            if l<=r and any(l<=x<=r or l<=y<=r for x,y in coords):
                found.append(candidate)
    add(((coords[0][0],coords[-1][1]),))
    add(xp)
    for i,j in proof[1]:
        if len(found)>=8:break
        add(((coords[i][0],coords[j-1][1]),))
    assert 1<=len(found)<=8
    return tuple(found)

def center(g):return min(.9,max(-.9,3.2*(g-.70)))
def q(t):return tuple(round(x*SCALE) for x in t)
def vectors(sample,rec,proof,g,w,choices):
    """The first block contains no source edit features. Geometry enters in differences."""
    avg=xx._average
    coords,raw=rec[:2]
    n=len(coords)
    masks,ordered,parts,frac=proof
    h=choices[0]
    root=z.width(coords,h)
    density=math.log1p(n)/5.
    def global_col(k):return avg([r[k] for r in raw])
    base=(1.,center(g),abs(center(g)),sample[1]-.7,w,root,root-w,frac,density,len(parts)==1,
          math.log1p(len(parts))*.5,frac<=.25,frac*density,frac*root,
          *(global_col(i) for i in (1,4,5,6,7,8,12,13)))
    edges={0,n}|{i for i,_ in parts}
    cols=list(zip(*masks,strict=True))
    means=[avg(c) for c in cols]
    mx=[max(c) for c in cols]
    gap=[max(avg(c[i:j]) for i,j in parts)-mean for c,mean in zip(cols,means,strict=True)]
    plus=(*means,*(mx[k] for k in (3,4,5,7,8,9,11,12,13,15)),
          *(gap[k] for k in (0,2,3,6,11,12,13)),
          *(means[k]*(1.-frac) for k in (4,5,7,8,9,11,12,13)),
          *(means[k]*(1.-density) for k in (0,5,7,8,11,12)))
    def area(out):
        l,r=out[0]
        ix=[i for i,(a,b) in enumerate(coords) if l<=a<=r or l<=b<=r]
        if not ix:ix=[min(range(n),key=lambda i:abs(coords[i][0]-l))]
        x,y=ix[0],ix[-1]+1
        ratio=(y-x)/n
        loc=(ratio,math.sqrt(ratio),ratio*ratio,x==0,y==n,x in edges,y in edges,x/n,
             ratio*root,ratio*frac,ratio*density,(r-l+1)/(coords[-1][1]-coords[0][0]+1),
             *(avg([row[i] for row in raw[x:y]]) for i in (0,1,5,6,7,12)))
        change=tuple(avg(c[x:y]) for c in cols)+tuple(max(cols[i][x:y]) for i in (3,4,5,7,8,9,11,13))
        return q(loc),q(change)
    a0,a1=area(h)
    vector=[]
    first=q(base);second=q(plus)
    for out in choices:
        u,v=area(out)
        vector.append(first+tuple(b-a for b,a in zip(u,a0,strict=True))+second+tuple(b-a for b,a in zip(v,a1,strict=True)))
    dims=tuple(map(len,(first,a0,second,a1)))
    assert dims==(22,18,47,24)
    return vector,dims

def training(sample,rec,model,op,proof):
    f=facts(sample,rec,model,op)
    return encode(sample,rec,op,proof,f)
def encode(sample,rec,op,proof,f):
    choices=proposals(sample,f,rec,op,proof)
    if not choices:return None
    g,w=f[:2]
    vec,dims=vectors(sample,rec,proof,g,w,choices)
    return choices,vec,dims,center(g),proof[3]<=.25

def rawscore(row,head):
    mean,scale,coef=head
    return math.fsum(max(-3.,min(3.,(v-m)*s))*u for v,m,s,u in zip(row[:len(mean)],mean,scale,coef,strict=True))

def _profile(answer,pair,e,code,rec,op,proof,model,recipe=None):
    sample=xm.sample64(answer,pair,e,model)
    f=facts(sample,rec,model,op)
    controls=legacy(f,code,model)
    if recipe is not None and recipe[0]<0:return controls,None,{}
    x=encode(sample,rec,op,proof,f)
    if x is None:return controls,None,{}
    options,vec,dims,r,low=x
    indices=range(6) if recipe is None else (recipe[1],)
    refinements={i:tuple(rawscore(v,model['joint'][str(i)]) for v in vec) for i in indices}
    return controls,(options,r,refinements),{}

def generate64(answer,storage,model,recipe=None):
    (blocks,op,records),code,marked=storage
    return [_profile(answer,pair,e,code,rec,op,proof,model,recipe)
        for (pair,e),rec,proof in zip(blocks,records,marked,strict=True)],op

def decide_one(profile,recipe):
    family,h,a,b,e,l,mode=recipe
    controls,encoded,cache=profile
    if family<0:return controls[h]
    prev=controls[1 if family==0 else 4]
    assert prev is not None
    if encoded is None:return prev
    actions,r,deltas=encoded
    assert prev==actions[0] or not prev
    key=h,a,l
    if key not in cache:
        items=deltas[h]
        best=round(ALPHA[a]*items[0],12);top=0
        if MOVE[l] is not None:
            for i,v in enumerate(items[1:],1):
                test=round(ALPHA[a]*v-.09-MOVE[l],12)
                if test>best:best=test;top=i
        cache[key]=best,top
    correction,pick=cache[key]
    margin=round((abs(r) if prev else -abs(r))+correction+SHIFT[b],12)
    if prev:
        return () if mode in (0,2) and margin<-COST[e] else actions[pick]
    return actions[pick] if mode in (0,1) and margin>COST[e] else ()

def decide64(profiles,op,recipe):
    return xm.sem_apply(sum((decide_one(p,recipe) for p in profiles),()),op)
def infer64(doc,answer,model):
    if not isinstance(doc,str) or not isinstance(answer,str):raise TypeError('Expected two strings')
    recipe=model['recipe']
    storage=prep64(doc,answer,recipe)
    profiles,op=generate64(answer,storage,model,recipe)
    return decide64(profiles,op,recipe)
