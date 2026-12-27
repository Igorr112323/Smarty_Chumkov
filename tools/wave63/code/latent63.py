"""AH. Conditional posterior for location, given an active document block."""
import math
import ground63 as base
import temporal63 as af
import resolve63 as res
import residual63 as rs
import proof63 as pr
def mean(q):return math.fsum(q)/max(1,len(q))
def dot(x,norm):
    mu,scale,beta,c=norm
    return c+math.fsum(max(-3.,min(3.,(t/4096.-m)/s))*u for t,m,s,u in zip(x,mu,scale,beta,strict=True))
def sigmoid(t):
    return 1./(1.+math.exp(-max(-50.,min(50.,t))))
def collect(a,b,words,e,model):
    state,ch=af.inputs(a,b,words,e,model)
    bounds,m,g,v,_,events,scale,extra=state
    first=bounds[0][2];last=bounds[-1][3]
    options=events if events else [(l,r,'=' if direct else '',4 if direct else 0) for _,_,l,r,direct in bounds]
    block=last+1-first
    mtotal=len(options)
    obs=[];pos=[]
    for k,(l,r,tag,strength) in enumerate(options):
        ix=[i for i,(start,end) in enumerate(b['coords']) if start<=r and l<=end]
        n=len(ix)
        digits=sum(bool(words[i][4]) for i in ix)
        unknown=sum(not b['lm'][i][5] for i in ix)
        lost=sum(words[i][3] and not b['lm'][i][5] for i in ix)
        rare=sum(words[i][3] and b['lm'][i][5]==1 for i in ix)
        unseen=sum((words[i][4] or (j and words[i][5])) and not b['lm'][i][5] for j,i in enumerate(ix))
        freq=[mean([ch[i][j] for i in ix]) for j in range(5)]
        overlap=[x for (_,_,p,q,_),x in zip(bounds,v) if l<=q and p<=r]
        z=[tag=='=',bool(tag) and tag!='=',strength==3,k==0,k+1==mtotal,k/max(1,mtotal-1),
            (r+1-l)/block,math.log1p(n),digits/max(1,n),unknown/max(1,n),lost/max(1,n),rare/max(1,n),
            unseen/max(1,n),mean(overlap),*freq,*rs.style(a[l:r+1])[:6]]
        obs.append(z);pos.append((l,r,tag=='='))
    avg=[mean(x) for x in zip(*obs)]
    delta=[max(x)-min(x) for x in zip(*obs)]
    feats=[base._fixed(z+[j-t for j,t in zip(z,avg)]) for z in obs]
    global_=base._fixed([math.log1p(len(words)),math.log1p(b['lm'][0][0]),math.log1p(mtotal),m[0],
           *g,*extra,*avg,*delta,*rs.style(a[first:last+1])[:7]])
    return (state,pos,global_,feats),ch
def post(inp,model):
    state,pos,x,features=inp
    prior=dot(x,model['shape'])
    z=[dot(v,model['place']) for v in features]
    shift=max(z)
    idx=sorted(range(len(pos)),key=lambda j:-z[j])[:32]
    total=math.fsum(math.exp(z[i]-shift) for i in idx)
    return prior,[(pos[i],math.exp(z[i]-shift)/total) for i in idx]
def offers(inp,postdata):
    state=inp[0]
    m=state[1]
    if m[1]:return []
    ps=[(l,r) for (l,r,s),_ in postdata[1] if not s]
    options=[((l,r),) for l,r in ps]
    if len(ps)>1:options.append(tuple(sorted(ps[:2])))
    return sorted({pr.agree(z,m,state[5],0) for z in options if z}-{()})
def difference(regions,gold,n):
    low,high=gold
    size=high+1-low
    b=len(regions)
    tq=q=hit=strict=0
    for l,r in regions:
        length=r+1-l
        t=max(0,min(high,r)+1-max(low,l))
        hit+=2*t>=size
        strict+=3*t>=length+size
        tq+=t;q+=length
    token=.75*(2*tq-.6*q)/n
    return 1.45*bool(hit)-.55*(b-hit)+token,2.*bool(strict)-.5*b+token
def expectation(act,full,n,posterior):
    u=difference(act,full,n)
    values=[(difference(act,(l,r),n),p) for (l,r,_),p in posterior]
    v=tuple(math.fsum(x[j]*p for x,p in values) for j in (0,1))
    return u,v
def apply(inp,model):
    state=inp[0]
    b,m,g,v,loc,e,t,adj=state
    prior,distribution=post(inp,model)
    actions=offers(inp,(prior,distribution))
    ref=(b[0][2],b[-1][3])
    n=ref[1]+1-ref[0]
    off=af.action(state,0,1,0,False)
    candidates=[]
    for z in actions:
        candidates.append((z,expectation(z,ref,n,distribution)))
    table=[]
    for j in (0,2,3):
        on=af.action(state,j,1,0,True)
        table.append((on,expectation(on,ref,n,distribution)))
    return off,g,t,adj,prior,table,candidates
def prefer(status,j,a,u):
    off,g,t,adj,prior,table,choices=status
    base,values=table[(0,2,3).index(j)]
    if not base or not choices:return base,-1.
    p=sigmoid(prior+a)
    def utility(q):
        (x,y),(z,w)=q
        return (1.-p)*((1.-u)*x+u*y)+p*((1.-u)*z+u*w)
    origin=best=utility(values)
    selected=base
    for code,proposal in choices:
        if code==base:continue
        gain=utility(proposal)
        if gain>best:best=gain;selected=code
    return selected,best-origin
def decide(status,recipe):
    j,gamma,k,cut,a,u,gap=recipe
    off,g,t,adj,prior,table,choices=status
    if g[j]-gamma*t+adj[k]<cut:return off
    z,h=prefer(status,j,a,u)
    return z if h>gap else table[(0,2,3).index(j)][0]
