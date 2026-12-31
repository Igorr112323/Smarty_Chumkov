"""XGF. Probability law on all disjoint sets of phrase intervals, pure Python."""
import math,re
from . import xx64 as xx
xm=xx.xm
xp=xx.xp
prep64=xx.prep64
_X=(2,1,1,0,1,1,2)
RIDGE=(2.,12.)
BETAS=(0.,.5,1.5,3.)
COSTS=(None,.07,.15,.275,.45)
BONUS=(0.,.04,.12)
LAWS=((0,0.,0.),)+tuple((d,b,r) for d in (1,2,3,4) for b in (-1.,0.,1.) for r in (0.,1.25))
_CUT=re.compile(r'[.?!…]+[»”")\]]*$')
_STOP=re.compile(r'[:;][»”")\]]*$')
_SOFT=re.compile(r'[,—–][»”")\]]*$')
_CONNECT=frozenset('однако зато поскольку хотя которые которую который если когда также причём например наоборот поэтому кроме более только итак вследствие следовательно значит но а причем тогда'.split())
_INF=-math.inf
_SCALE=10**12

def _layout(a,pair,rec):
    b,words=pair
    coords=rec[0];n=len(coords)
    m=min(10,n,2+(n+5)//6)
    ends={p[1] for p in b['bounds']}
    cue=[.48*z[0]+.14*z[6]+.38*z[7] for z in rec[1]]
    priority=[1.]*(n+1);change=[0.]*(n+1)
    for i in range(1,n):
        start,end=coords[i-1]
        text=a[start:end+1]
        after=a[end+1:coords[i][0]]
        right=a[coords[i][0]:coords[i][1]+1]
        if i in ends or '\n' in after or _CUT.search(text):v=1.
        elif _STOP.search(text) or right in ('–','—','•','-'):v=.84
        elif _SOFT.search(text) or words[i][0] in _CONNECT:v=.59
        elif right.startswith(('«','“','(')):v=.30
        else:v=0.
        priority[i]=v
        change[i]=abs(xx._average(cue[max(0,i-4):i])-xx._average(cue[i:i+4]))
    points={0,n}
    while len(points)<m+1:
        def key(i):
            spacing=min(abs(j-i) for j in points)
            return (2.3*priority[i]+.8*change[i]+min(1.,spacing/5.),spacing,-i)
        points.add(max((i for i in range(1,n) if i not in points),key=key))
    pt=sorted(points)
    edges=[]
    for j in range(1,m+1):
        y=pt[j]
        for i in range(j):
            x=pt[i]
            edges.append((i,j,x,y,coords[x][0],coords[y-1][1]))
    assert len(edges)==m*(m+1)//2
    return m,edges,priority,change,cue,pt

def features(rec,layout,rank,pair,events):
    m,edges,priority,change,cue,pt=layout
    n=len(cue)
    length=rec[0][-1][1]+1-rec[0][0][0]
    tokens=rec[1];avg=xx._average
    base=[math.fsum(t*u for t,u in zip(row,rank,strict=True)) for row in tokens]
    center=avg(base);z=[max(-6.,min(6.,v-center)) for v in base]
    total=math.fsum(z);raw=math.fsum(cue)
    means=[avg(cue[i:j]) for i,j in zip(pt,pt[1:])]
    global_values=(1.,math.log1p(n)/5.,math.log1p(length)/7.,math.log1p(m)/2.5,
        max(change),math.log1p(len(pair[0]['bounds']))/3.,raw/n,max(means)-min(means),min(means),
        min(1.,sum(r[5] for r in tokens)),avg([r[12] for r in tokens]),
        sum(int(t[5]) for t in pair[1])/n,sum(h-l+1 for l,h,tag,_ in events if tag=='=')/length,
        (max(z)-min(z))*.2)
    result=[]
    for i,j,x,y,l,h in edges:
        span=z[x:y];mass=math.fsum(span);inside=mass/(y-x)
        other=(total-mass)/(n-y+x) if y-x<n else inside
        left=avg(span[:3])-avg(z[max(0,x-3):x]) if x else 0.
        right=avg(span[-3:])-avg(z[y:y+3]) if y<n else 0.
        u=avg(cue[x:y]);v=(raw-u*(y-x))/(n-y+x) if y-x<n else u
        width=(y-x)/n
        def col(k):return avg([q[k] for q in tokens[x:y]])
        values=(1.,width,width*width,math.sqrt(width),(h+1-l)/length,math.log1p(y-x)/5.,
            float(x==0),float(y==n),priority[x],priority[y],priority[x]*priority[y],
            min(1.,sum(priority[t]==1. for t in range(x+1,y))/3.),
            inside,inside-other,max(span),min(span),left,right,min(left,right),
            u,u-v,col(7),col(5),col(1),col(4),max(change[x],change[y]),
            avg(cue[max(x,y-3):y])-avg(cue[x:min(y,x+3)]),col(12))
        row=values+(global_values if i==0 and j==m else (0.,)*14)
        assert len(row)==42
        result.append(row)
    return result

def _lse(v):
    peak=max(v)
    return peak+math.log(math.fsum(math.exp(t-peak) for t in v)) if peak!=_INF else _INF

def prior(m,k):
    count=math.comb(m+k,2*k)-int(k==1)
    return -math.log(count)-(k-1)*math.log(4.) if count else _INF

def forward(m,z):
    """Each path either skips the last atom or ends in one interval."""
    f=[[_INF]*(m+1) for _ in range(m+1)]
    f[0][0]=0.
    whole=m*(m-1)//2
    for j in range(1,m+1):
        f[j][0]=0.
        offset=j*(j-1)//2
        for k in range(1,j+1):
            terms=[f[j-1][k]]+[f[i][k-1]+z[offset+i] for i in range(k-1,j) if offset+i!=whole]
            f[j][k]=_lse(terms)
    return f

def posterior(m,z,f,b,r):
    whole=m*(m-1)//2
    last=[z[whole]+b]+[f[m][k]+prior(m,k)+(k-1)*r for k in range(1,m+1)]
    norm=_lse(last)
    prob=[math.exp(t-norm) for t in last]
    out=[0.]*len(z);out[whole]=prob[0]
    adj=[[0.]*(m+1) for _ in range(m+1)]
    adj[m][1:]=prob[1:]
    for j in range(m,0,-1):
        offset=j*(j-1)//2
        adj[j-1][0]+=adj[j][0]
        for k in range(1,j+1):
            if not adj[j][k]:continue
            g=adj[j][k]
            base=f[j][k]
            adj[j-1][k]+=g*math.exp(f[j-1][k]-base)
            for i in range(k-1,j):
                if offset+i==whole:continue
                q=g*math.exp(f[i][k-1]+z[offset+i]-base)
                adj[i][k-1]+=q
                out[offset+i]+=q
    assert abs(adj[0][0]+prob[0]-1.)<1.e-8
    assert abs(math.fsum(out)-prob[0]-math.fsum(k*t for k,t in enumerate(prob)))<1.e-8
    return out,norm,prob

def _matching(actions,truth,coords):
    out=[]
    for l,h in actions:
        v=[i for i,(a,b) in enumerate(coords) if l<=a<=h or l<=b<=h]
        s=v[0] if v else 0;t=s+len(v)
        row=[];support=[]
        for j,(x,y,u,w) in enumerate(truth):
            if 2*(min(h,w)-max(l,u)+1)>=max(h,w)-min(l,u)+1:row.append(j)
            fraction=max(0,min(t,y)-max(s,x))
            if fraction:support.append((j,fraction))
        out.append((row,support))
    return out

def _expect(matrix,mu,n):
    return tuple((math.fsum(mu[i] for i in ix),math.fsum(mu[i]*c for i,c in covered)/n)
                  for ix,covered in matrix)

def _profile(a,pair,events,rec,model,recipe=None):
    sample=xm.sample64(a,pair,events,model)
    state=sample[0]
    control=xx._control(sample,model)
    raw,enabled=control[2]
    if not enabled:return ((raw,()),None,{})
    order,slots=xx._options(state,rec,control)
    src=None
    if len(order[2])>1:
        rank,heads=model['locator'][1]
        src=xx.logits(rec,rank,heads[1])
        mat=xx._risk_matrix(rec,slots)
        gains=xx._expected(src,[row[0] for row in rec[3]],-1.,mat)
        raw=xx._decision((order,slots,{(1,1,0):gains}),_X)
    baseline=(raw,raw)
    if len(raw)!=1 or state[1][1] or state[1][2] or recipe is not None and recipe[1]<0:
        return baseline,None,{}
    layout=_layout(a,pair,rec)
    m,edges=layout[:2]
    allowed=[]
    for j,(u,v,_,_,l,h) in enumerate(edges):
        out=((l,h),)
        if tuple(xm.proof.agree(out,state[1],state[5],2))==out:allowed.append(j)
    if not allowed:return baseline,None,{}
    gate=xm.gate64(sample,model)[12]
    p=1./(1.+math.exp(-max(-3.,min(3.,9.*(gate-.70)-.55))))
    n=len(rec[0]);t=max(.60,min(1.75,math.sqrt(n/40.)))
    actions=[raw[0]]+[edges[j][4:6] for j in allowed]
    d=[sum(l<=a<=h or l<=b<=h for a,b in rec[0])/n for l,h in actions]
    positions=[(edges[j][0],edges[j][1],j) for j in allowed]
    rank,heads=model['locator'][1]
    ids=range(len(LAWS)) if recipe is None else (recipe[1],)
    modes={LAWS[j][0] for j in ids}
    expectations={};calcs={}
    if modes&{0,3,4}:
        if src is None:src=xx.logits(rec,rank,heads[1])
        logit=[v-row[0] for v,row in zip(src,rec[3],strict=True)]
        denom=_lse(logit)
        old=_expect(_matching(actions,rec[2],rec[0]),[math.exp(q-denom) for q in logit],n)
    if modes-{0}:
        features_local=features(rec,layout,rank,pair,events)
        matrix=_matching(actions,[z[2:] for z in edges],rec[0])
        for h in {(k-1)%2 for k in modes if k}:
            scores=[xx._dot(x,model['setpost'][h]) for x in features_local]
            calcs[h]=(scores,forward(m,scores))
    cache={}
    for j in ids:
        kind,b,r=LAWS[j]
        if kind==0:law=old
        else:
            h=(kind-1)%2
            key=h,b,r
            if key not in cache:
                scores,f=calcs[h]
                mu,_,_=posterior(m,scores,f,b,r)
                cache[key]=_expect(matrix,mu,n)
            law=cache[key]
            if kind>=3:law=tuple((.5*(x+u),.5*(y+v)) for (x,y),(u,v) in zip(law,old,strict=True))
        expectations[j]=tuple((p*hit,t*(2.*p*match-.58*frac)) for (hit,match),frac in zip(law,d,strict=True))
    return baseline,(m,actions,positions,expectations),{}

def _better(x,y):
    if x is None:return y
    if y is None:return x
    return x if (-x[0],len(x[1]),x[1])<=(-y[0],len(y[1]),y[1]) else y

def schedule(m,positions,score,single):
    """The best admissible nonempty set. A negative singleton may be necessary."""
    f=[None]*(m+1)
    empty=(0,())
    q=0
    for j in range(1,m+1):
        best=f[j-1]
        while q<len(positions) and positions[q][1]==j:
            a,_,index=positions[q]
            prev=empty if single else _better(f[a],empty)
            now=(prev[0]+score[q],prev[1]+(q+1,))
            best=_better(best,now)
            q+=1
        f[j]=best
    assert q==len(positions) and f[m] is not None
    return f[m]

def _decision(profile,recipe):
    c,j,weight,cost,bonus=recipe
    baseline,info,cache=profile
    if j<0 or info is None:return baseline[c]
    key=j,weight,cost
    if key not in cache:
        m,actions,positions,law=info
        beta=BETAS[weight];gamma=COSTS[cost] or 0.
        scores=[round((j0+beta*t0-gamma)*_SCALE) for j0,t0 in law[j]]
        value,ids=schedule(m,positions,scores[1:],cost==0)
        cache[key]=(value-scores[0],tuple(actions[i] for i in ids))
    margin,result=cache[key]
    return result if margin>round(BONUS[bonus]*_SCALE) else baseline[c]

def generate64(answer,storage,model):
    blocks,op,records=storage
    return [_profile(answer,pair,ev,rec,model)
            for (pair,ev),rec in zip(blocks,records,strict=True)],op

def decide64(profiles,op,recipe):
    return xm.sem_apply(sum((_decision(p,recipe) for p in profiles),()),op)

def infer64(doc,answer,model):
    if len(doc)>65536 or len(answer)>4096:raise ValueError('Shared E2 long path required')
    blocks,op,records=prep64(doc,answer)
    if op[0]=='clear':return ()
    recipe=model['recipe']
    out=[]
    for (pair,ev),rec in zip(blocks,records,strict=True):
        out.extend(_decision(_profile(answer,pair,ev,rec,model,recipe),recipe))
    return xm.sem_apply(tuple(out),op)
