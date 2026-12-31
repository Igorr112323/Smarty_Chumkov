"""XS: answer-state gate, conditional span boundaries, directional fact checks.

Only Python's standard library, the unmodified E2 runtime and sem64 are needed.
The caller passes an isolated model dictionary with a frozen recipe attached.
"""
import math
if __package__:
    from . import entry63 as _q
    from .sem64 import inspect_features64
else:
    from spanver import entry63 as _q
    from sem64 import inspect_features64

Q_RECIPE=(1,3,3,0.7,0.25,3)
Q_LABEL='Q-18651'
BASE=_q._lib_ground
SCALE=4096
ALPHAS=(0.,0.35,0.65,0.85)
BIASES=tuple(i/10 for i in range(-6,19,2))
GAMMAS=(-1.2,-0.6,0.,0.6,1.2)
UNCHANGED=('keep',0,0)
DETACHED=(UNCHANGED,(0.,)*8)

def menu64():
    out=[]
    for use in (1,0):
        out.append((use,0,0.,0.,None,-1))
        for alpha in ALPHAS:
            for bias in BIASES:
                out.append((use,1,alpha,bias,None,-1))
                out.extend((use,1,alpha,bias,gamma,form) for gamma in GAMMAS for form in range(3))
    return out

def _reference(doc,answer,theta):
    if answer.strip() in BASE._HDR.sub('\n',doc):return ()
    cfg={'name':Q_LABEL,'stage':'Q','weights':{'theta':theta},'recipe':Q_RECIPE}
    spans,_=_q.analyze(answer,doc,cfg)
    return tuple((t['start'],t['end']) for t in spans)

def _apply(coords,op):
    if op[0]=='clear':return ()
    if op[0]!='add':return coords
    a,b=op[1],op[2]-1
    return tuple(sorted([(l,r) for l,r in coords if l>b or r<a]+[(a,b)]))

def prepare64(doc,answer,semantic=True):
    """Unlabelled features for one request. Retain existing LM anchor positions."""
    text=BASE._HDR.sub('\n',doc)
    op,z=inspect_features64(text,answer) if semantic else DETACHED
    saved=_q._seg_request.set({})
    other=_q._shape_cache.set((set(),set(),{}))
    try:
        blocks=list(BASE._segments(answer))
        if len(blocks)!=1:return None,op,z
        loc,us=blocks[0]
        cache={}
        copied=set()
        identical=answer.strip() in text
        idx=_q._lib_lean.docindex(text,cache,copied,identical)
        rows=[BASE._norm(raw,cache) for _,_,raw in loc]
        lm,links=BASE._next_counts(idx,rows,[{},{},0,-1,-1])
        bounds=[]
        for l,r in us:
            start,end=loc[l][0],loc[r-1][1]
            bounds.append((l,r,start,end-1,identical or answer[start:end] in copied))
        b={'bounds':bounds,'coords':[(l,r-1) for l,r,_ in loc],'lm':lm}
        events=_q.evidence(answer,doc,'Q')
        return (b,rows,links,events),op,z
    finally:
        _q._shape_cache.reset(other)
        _q._seg_request.reset(saved)

def _integer(values):
    return tuple(round(t*SCALE) for t in values)

def _link_features(rows,lm,links):
    """Spatially compact evidence vs individually recalled, scattered words."""
    n=len(rows)
    point=[p for (p,_),row in zip(links,rows) if row[3] and p>=0]
    unique=sorted(set(point))
    count=max(1,len(point))
    transitions=max(1,len(point)-1)
    distances=[b-a for a,b in zip(point,point[1:])]
    near=sum(0<r<=4 for r in distances)/transitions
    back=sum(r<0 for r in distances)/transitions
    same=sum(abs(r)<=12 for r in distances)/transitions
    spread=math.log1p(unique[-1]-unique[0])/math.log1p(max(1,lm[0][0])) if unique else 0.
    measures=[]
    for radius in (8,32):
        i=best=0
        for j,p in enumerate(unique):
            while p-unique[i]>radius:i+=1
            best=max(best,j+1-i)
        measures.append(best/count)
    missing=run=longest=rare=anchors=0
    unseen=set()
    frequent=repeat=bigrams=0
    for row,stat in zip(rows,lm):
        if row[3]:
            anchors+=1
            if not stat[5]:
                missing+=1;run+=1
                longest=max(longest,run)
                unseen.add(row[1])
            else:
                run=0
                rare+=stat[5]==1
                frequent+=stat[5]>=4
        repeat+=stat[8]>0
        bigrams+=stat[9]>0
    d=max(1,anchors)
    return (near,back,same,spread,*measures,len(unique)/count,rare/d,frequent/d,anchors/n,
            missing/d,longest/d,longest/(longest+3),len(unseen)/(len(unseen)+4),repeat/n,bigrams/n)

def _gate_features(answer,static,x,ch,q,prior):
    b,rows,links,events=static
    bounds,adj,risks,local,m=x
    lm=b['lm']
    n=len(ch)
    ndoc=lm[0][0]
    f=_q._lib_monotone.summary(answer,rows,lm,ch,ndoc,False)
    cue=_q._lib_residual.style(answer)[:8]
    k=len(bounds)
    values=local[1]
    mean=math.fsum(values)/k
    eligible=[r-l for l,r,_,_,skip in bounds if not skip]
    available=sum(eligible)/n
    baseline=sum(r-l+1 for l,r in q)/max(1,len(answer))
    high=max(values)
    low=min(values)
    channels=tuple(math.fsum(z)/n/(14 if j==3 else 1) for j,z in enumerate(zip(*ch)))
    spread=math.fsum((u-mean)**2 for u in values)/k
    unsupported=math.fsum(1 for e in events if e[2] not in ('','='))/max(1,len(events))
    scalar=(math.log1p(n)/5,math.log1p(ndoc)/8,n/max(1,ndoc+n),
            math.log1p(k)/3,bool(k>1),available,bool(q),baseline,prior,
            risks[1][3],risks[0][0],mean,high,low,high-low,spread**.5,
            m[0],m[1],m[2],bool(m[3]),bool(m[4]),bool(m[5]),unsupported)
    linksf=_link_features(rows,lm,links)
    joint=((1-m[0])*high, f[0]*f[3],f[1]*(1-f[3]),f[3]*math.log1p(n)/5,
           (1-linksf[0])*f[0],(1-linksf[4])*f[3],mean*math.log1p(n)/5,
           max(0.,high-.65),max(0.,mean-.65),max(0.,f[3]-.5))
    return _integer((*f,*cue,*channels,*scalar,*linksf,*joint))

def _position_features(answer,static,x,ch,q):
    b,rows,links,ev=static
    bounds,_,_,local,_=x
    coords=b['coords']
    lm=b['lm']
    n=len(rows)
    active=set()
    confirmed=set()
    for l,r,t,v in ev:
        if not t:continue
        if t=='=':confirmed.update(range(l,r+1))
        elif v>=2:active.update(range(l,r+1))
    qactive=set()
    for l,r in q:qactive.update(range(l,r+1))
    values=[]
    for i,(l,r,s,e,skip) in enumerate(bounds):
        for j in range(l,r):
            p,t=coords[j]
            row=rows[j]
            raw=answer[p:t+1]
            stat=lm[j]
            a,mass,c,d,f=ch[j]
            prev=answer[coords[j-1][1]] if j else ''
            left_split=j>0 and prev in ',:;–—.!?'
            end_split=raw[-1] in ',:;–—.!?'
            anchor=links[j][0]
            adj=bool(j and anchor>=0 and links[j-1][0]>=0 and 0<anchor-links[j-1][0]<=3)
            values.append((row[3],row[4],row[5],not stat[5],bool(stat[6]),bool(stat[7]),stat[5]==1,
                           a,mass,c,d/14,f,local[1][i],int(skip),p in active,p in confirmed,p in qactive,
                           adj,min(1.,len(raw)/12.),int(left_split),int(end_split),
                           j==0,j==n-1,j==l,j==r-1,j/max(1,n-1),i/max(1,len(bounds)-1),
                           (j-l)/max(1,r-l-1),min(1.,(r-l)/30.)))
    output=[]
    for j,row in enumerate(values):
        neighbor=[]
        for k in (j-1,j+1):
            if k<0 or k>=n:neighbor.extend((0.,)*7)
            else:
                v=values[k]
                neighbor.extend((v[3],v[4],v[9],v[10],v[11],v[12],v[16]))
        output.append(_integer((*row,*neighbor)))
    return output

def design64(answer,record,theta,need_positions=True):
    """Fold-dependent design, before either classification or localization."""
    raw,op,z=record
    b,rows,_,events=raw
    x,ch=_q._lib_reach.inputs(answer,b,rows,events,theta)
    bounds,adj,risks,values,m=x
    q=tuple(tuple(p) for p in _q._lib_reach.decide(x,Q_RECIPE))
    prior=max(-3.,min(3.,8.*(risks[1][3]-adj[3]-.7)))
    if m[4]:prior=max(prior,.35)
    veto=bool(m[2] or all(unit[4] for unit in bounds))
    vector=_gate_features(answer,raw,x,ch,q,prior)
    pos=_position_features(answer,raw,x,ch,q) if need_positions else None
    return vector,_integer(z),pos,ch,q,prior,veto,op,b['coords'],x

def _scores(spec,row):
    mean,scale,weights=spec
    x=[max(-3.,min(3.,(t/SCALE-m)*s)) for t,m,s in zip(row,mean,scale,strict=True)]
    return tuple(math.fsum(a*w for a,w in zip(x,coeff[:-1],strict=True))+coeff[-1] for coeff in weights)

def _logit_parts(spec,row):
    clean,full,local=_scores(spec,row)
    return max(full,local)+math.log1p(math.exp(-abs(full-local)))-clean,full-local

def _first_median(weights):
    target=math.fsum(weights)*.5
    total=0.
    for j,w in enumerate(weights):
        total+=w
        if total>=target:return j
    return len(weights)-1

def _endpoints(spec,features,coords):
    """Constrained joint law of endpoints. Compute both marginal medians in O(n)."""
    start,end=zip(*(_scores(spec,row) for row in features))
    n=len(start)
    top=-math.inf
    left=li=ri=0
    for j,r in enumerate(end):
        if start[j]>start[left]:left=j
        score=start[left]+r
        if score>top:li,ri,top=left,j,score
    lmax,rmax=max(start),max(end)
    p=[math.exp(t-lmax) for t in start]
    q=[math.exp(t-rmax) for t in end]
    w=0.
    sl=[0.]*n
    for j in range(n-1,-1,-1):
        w+=q[j]
        sl[j]=p[j]*w
    w=0.
    sr=[]
    for j in range(n):
        w+=p[j]
        sr.append(q[j]*w)
    lmed,rmed=_first_median(sl),_first_median(sr)
    if rmed<lmed:rmed=lmed
    return ((coords[li][0],coords[ri][1]),),((coords[lmed][0],coords[rmed][1]),)

def state64(design,model):
    raw,sem,pos,ch,q,prior,veto,op,coords,_=design
    full=((coords[0][0],coords[-1][1]),)
    best,median=_endpoints(model['boundary'],pos,coords)
    logits=(_logit_parts(model['gate0'],raw),_logit_parts(model['gate'],raw+sem))
    return q,prior,veto,op,logits,(best,median,q or median,full)

def _positive(odds,prior,alpha,bias):
    return (1.-alpha)*odds+alpha*prior+bias>=0.

def choose64(state,recipe):
    use,go,alpha,bias,gamma,form=recipe
    q,prior,veto,op,logits,bounds=state
    if not go:out=q
    else:
        odds,diff=logits[use]
        if veto or not _positive(odds,prior,alpha,bias):out=()
        elif gamma is not None and gamma>diff:out=bounds[form]
        else:out=bounds[3]
    return _apply(out,op) if use else out

def infer64(doc,answer,model):
    """Frozen product path. Offsets are zero-based and inclusive."""
    theta=model['theta']
    if len(answer)>4096 or len(doc)>65536:
        return _reference(doc,answer,theta)
    use,go,alpha,bias,gamma,form=model['recipe']
    data=prepare64(doc,answer,bool(use))
    raw,op,z=data
    if raw is None:return _apply(_reference(doc,answer,theta),op)
    if op[0]=='clear':return ()
    d=design64(answer,data,theta,False)
    v,sem,_,ch,q,prior,stop,_,coords,x=d
    if not go:return _apply(q,op)
    if stop:return _apply((),op)
    odds,diff=_logit_parts(model['gate'] if use else model['gate0'],v+sem if use else v)
    if not _positive(odds,prior,alpha,bias):result=()
    elif gamma is None or gamma<=diff:result=((coords[0][0],coords[-1][1]),)
    elif form==2 and q:result=q
    else:
        features=_position_features(answer,raw,x,ch,q)
        best,median=_endpoints(model['boundary'],features,coords)
        result=best if form==0 else median
    return _apply(result,op)
