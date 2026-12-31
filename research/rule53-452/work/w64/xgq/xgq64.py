"""XGQ. Label-independent word fields, exact segment maximisation and committee stability."""
import itertools,math
from . import xgn64 as parent
j=parent.parent;xm=parent.xm;xx=parent.xx;z=parent.z;slots=parent.slots
avg=xm._mean;pack=parent.pack
PARENT=(0,0,0,1,2,0,0)
SHAPES=((0,0),(0,60),(18,60))
VOTES=(0,2,3)
PROTECT=(-.50,0.,.25)
DEAD=(0.,.08,.22)
RIDGE=(12.,32.,48.)
SCALE=10**8
def menu64():
    return ([(-1,i,0,0,0,0) for i in range(7)]
            +list(itertools.product(range(2),range(3),range(3),range(3),range(3),range(4))))

def fields(answer,pair,rec,bounds):
    """Static lexical signals. No fitted state, scores, or annotations."""
    coords,raw=rec[:2];words=pair[1]
    n=len(raw)
    assert n>0 and len(coords)==len(words)==n
    fine,coarse=bounds
    cut={l for l,_ in fine}|{n}
    major={l for l,_ in coarse}|{n}
    marks=[False]*(n+1)
    for i in range(1,n):
        prev=answer[coords[i-1][0]:coords[i-1][1]+1]
        marks[i]=bool(slots._END.search(prev) or slots._EDGE.search(prev) or
                      '\n' in answer[coords[i-1][1]+1:coords[i][0]])
    rare=avg([t[0] for t in raw])
    joined=avg([t[7] for t in raw])
    rows=[];hint=[];summary=[]
    for a,b in fine:
        assert len(rows)==a
        freq=avg([t[0] for t in raw[a:b]])
        weak=avg([t[7] for t in raw[a:b]])
        for i in range(a,b):
            r=raw[i];word=words[i]
            entity=bool(word[4] or word[5])
            essential=bool(word[3] or entity)
            flag=essential and (r[0]>0 or r[1]>0 or (r[6]>=.5 and r[7]>=.75))
            hint.append(flag)
            rows.append(pack((1.,*r[:16],r[18],r[24],r[26],r[32],r[34],r[40],
                       r[0]-rare,r[7]-joined,entity,entity*r[0],flag,i in cut or i+1 in cut,
                       marks[i] or marks[i+1],freq,weak,freq-rare,weak-joined)))
            summary.append((r[0],r[1],r[3],r[6],r[7],r[12],r[13],entity,flag,freq,weak))
    assert len(rows)==len(hint)==n
    edges=[]
    for t in range(n+1):
        a,b=summary[max(0,t-1)],summary[min(t,n-1)]
        values=[1.,t==0 or t==n,t in cut,t in major,marks[t]]
        for k in (0,1,3,4,5,7,8,9,10):
            values.extend((max(a[k],b[k]),abs(a[k]-b[k])))
        edges.append(pack(values))
    return tuple(rows),tuple(edges),tuple(hint),tuple(summary)

def linear(values,head):
    mu,scale,coeffs=head
    a=[min(3.,max(-3.,(v-m)*s)) for v,m,s in zip(values,mu,scale,strict=True)]
    return tuple(round(math.fsum(z*b for z,b in zip(a,w,strict=True)),10) for w in coeffs)
def trace(inputs,head):
    if head is None:return (0,)*len(inputs)
    m,s,coefs=head
    w,=coefs
    signs=[]
    for vec in inputs:
        raw=math.fsum(min(3.,max(-3.,(v-b)*r))*q for v,b,r,q in zip(vec,m,s,w,strict=True))
        signs.append(round(max(-1.,min(1.,round(raw,10)))*SCALE))
    return tuple(signs)
def best(body,edges,hint,shape):
    """Maximise over [left,right), requiring a supported content clue. Prefix scan, O(n)."""
    cost,eta=shape
    assert len(edges)==len(body)+1 and len(hint)==len(body)
    high=None;eligible=None;total=0;winner=None
    for i,t in enumerate(body):
        begin=(eta*edges[i]-total,-i)
        if high is None or begin>high:high=begin
        if hint[i]:eligible=high
        total+=100*t-cost*SCALE
        if eligible is not None:
            score=eligible[0]+total+eta*edges[i+1]
            if score>0:
                option=score,eligible[1],-i-1
                if winner is None or option>winner:winner=option
    if winner is None:return None
    return -winner[1],-winner[2],winner[0]
def proposal(observation,body,edge,shape):
    coords,static,sem,op,g,w,r,h=observation
    winner=best(body,edge,static[2],shape)
    if winner is None:return None
    l,b,score=winner
    j=((coords[l][0],coords[b-1][1]),)
    if tuple(xm.proof.agree(j,sem[0],sem[1],2))!=j or xm.sem_apply(j,op)!=j:return None
    return j,l,b,score
def overlap(first,second):
    if not first or not second:return 0,1
    a,b=first[0];x,y=second[0]
    shared=max(0,min(b,y)-max(a,x)+1)
    return shared,(b-a+1)+(y-x+1)-shared
def observe(sample,rec,op,g,w,h,static):
    state=sample[0]
    if op[0] in ('clear','add') or state[1][1] or state[1][2] or len(h)>1:return None
    if h and xm.sem_apply(h,op)!=h:return None
    if not any(static[2]):return None
    return rec[0],static,(state[1],state[5]),op,g,w,sample[1],h
def descriptor(obs,choice,voters,body,edges):
    coords,static,_,op,g,w,r,h=obs
    _,_,_,summary=static
    j,l,b,score=choice
    n=len(summary);span=b-l
    a,z=parent.segment(coords,h) if h else (0,0)
    span_h=(z-a)/n
    h_i,h_u=overlap(j,h)
    votes=[overlap(j,q[0] if q else ()) for q in voters]
    k=sum(2*i>=u for i,u in votes)
    assert len(votes)==3 and 0<=k<=3
    inside=body[l:b]
    outside=body[:l]+body[b:]
    mid=avg(inside)/SCALE
    other=avg(outside)/SCALE if outside else mid
    details=[1.,g-.70,r-.70,w,math.log1p(n)/5.,n<=20,n>=60,
             bool(h),span_h,a/n,(n-z)/n,span/n,l/n,(n-b)/n,span_h-span/n,h_i/h_u,
             span==n,span<=3,l==0 or b==n,math.log1p(span)/5.,
             k/3.,avg([i/u for i,u in votes]),sum(v is not None for v in voters)/3.,
             mid,other,mid-other,max(inside)/SCALE,score/(100*SCALE*span),
             max(edges[l],edges[b])/SCALE,min(edges[l],edges[b])/SCALE]
    for axis in (0,3,4,7,8,9):
        seq=tuple(t[axis] for t in summary)
        local=avg(seq[l:b]);surround=avg(seq[:l]+seq[b:]) if outside else local
        details.extend((avg(seq),local,local-surround))
    return j,k,pack(details)
def design(obs,committee):
    if obs is None:return (None,)*3
    rows,edges=obs[1][:2]
    traces=[(trace(rows,b),trace(edges,e)) for b,e in committee]
    assert len(traces)==4
    results=[]
    for shape in SHAPES:
        first=proposal(obs,*traces[0],shape)
        if first is None:results.append(None);continue
        voters=[proposal(obs,*t,shape) for t in traces[1:]]
        results.append(descriptor(obs,first,voters,*traces[0]))
    return tuple(results)
def estimate(values,heads):
    if values is None or heads is None:return None
    j,k,vec=values
    (role,),utility=(linear(vec,q) for q in heads)
    return j,k,role,*utility
def _profile(answer,pair,events,rec,op,coding,evidence,model):
    old=j._profile(answer,pair,events,rec,op,coding,model)
    controls,raw,_,_,_,options=old
    controls=controls+(j.decide_one(old,parent.PARENT),)
    g,w,off,on,possible,ae=raw
    h=options[0]
    sample=xm.sample64(answer,pair,events,model)
    policy=parent.project(parent.design(sample,pair,rec,op,g,w,on,h,evidence),model)
    prior=parent.decide_one((controls,policy),PARENT)
    controls+=(prior,)
    if op[0] in ('clear','add') or sample[0][1][1] or sample[0][1][2] or len(h)>1:
        return controls,h,(None,)*3
    data=fields(answer,pair,rec,evidence[0])
    obs=observe(sample,rec,op,g,w,h,data)
    committee,heads=model['partial']
    values=design(obs,committee)
    out=tuple(estimate(v,head) for v,head in zip(values,heads,strict=True))
    return controls,h,out
def prep64(document,answer):return parent.prep64(document,answer)
def generate64(answer,storage,model):
    (blocks,op,records),coding,marks=storage
    return [_profile(answer,pair,events,rec,op,coding,mark,model)
            for (pair,events),rec,mark in zip(blocks,records,marks,strict=True)],op
def decide_one(profile,recipe):
    base,axis,votes,protection,threshold,mode=recipe
    controls,h,options=profile
    if base<0:return controls[axis]
    prev=controls[6-base]
    q=options[axis]
    if q is None or (prev and prev!=h):return prev
    action,k,role,uj,uh=q
    if k<VOTES[votes] or role<=PROTECT[protection]:return prev
    gap=DEAD[threshold]
    if not prev:return action if mode in (1,2,3) and uj>gap else ()
    if mode==3 and uj< -gap and uh< -gap:return ()
    if mode in (0,1,3) and round(uj-uh,10)>gap:return action
    return prev
def decide64(profiles,op,recipe):
    return xm.sem_apply(sum((decide_one(p,recipe) for p in profiles),()),op)
def infer64(document,answer,model):
    return decide64(*generate64(answer,prep64(document,answer),model),model['recipe'])
