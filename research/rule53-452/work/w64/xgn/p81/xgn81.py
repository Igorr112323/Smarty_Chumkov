"""XGN-81 compact short path. Fixed XGJ-799 with one optional addition before sem_apply."""
import re, math
from spanver import xgj64 as j
z=j.z;xm=j.xm;xx=j.xx;avg=j.avg
RECIPE=(0,0,0,1,2,0,0)
def correction(x,h):
    mu,scale,coeff=h
    assert len(coeff)==2
    v=tuple(max(-3.,min(3.,(a-b)*s/1048576.)) for a,b,s in zip(x,mu,scale,strict=True))
    e,t=(math.fsum(q*r for q,r in zip(v,w,strict=True))/4096. for w in coeff)
    return e,t,min(.16,max(-.16,.5*(e+t)/9.))
def active(gnew,g,w,possible,coding,head):
    if not possible:return gnew>=.70
    side=g>=.70
    s=-1 if side else 1
    values=z.vector(1,coding,(),gnew,w)
    offset=z._offset(values,s,head)
    p=1./(1.+math.exp(-z.mf.clip(math.log(13./27.)+9.*(gnew-.70),6.)))
    prior=(s*(2.*p-.65),s*(p-1.),0.,0.,0.)
    a,b,c,d,e=(s*(v+.25*y) for v,y in zip(prior,offset,strict=True))
    value=a+.1*b+.1*c+.2*d+.1*e
    return value>=-.08 if side else value>0.
_END=re.compile(r'[.?!;…]+[»"”)\]]*$')
_EDGE=re.compile(r'[,:—–]+[»"”)\]]*$')
_BREAK=frozenset('а но однако хотя зато причем тогда напротив кроме'.split())
def _form(v):
    return v.strip(' \t\r\n.,;:!?…–—-()[]{}«»"\'').lower().replace('ё','е')

def groups(text,coords,words,fine):
    n=len(words)
    assert n==len(coords)
    seen=0;out=[];limit=24 if fine else 48
    for pos in range(1,n):
        l,r=coords[pos-1]
        prev=text[l:r+1]
        newline='\n' in text[r+1:coords[pos][0]]
        if (pos-seen>=limit or newline or _END.search(prev)
            or (fine and (_EDGE.search(prev) or _form(words[pos][0]) in _BREAK))):
            out.append((seen,pos));seen=pos
    if seen<n:out.append((seen,n))
    return tuple(out)

def margin(g):return max(-.9,min(.9,3.2*(g-.70)))
def pack(values):return tuple(xm._round(v) for v in values)
def segment(coords,span):
    l,h=span[0]
    hits=[i for i,(x,y) in enumerate(coords) if l<=x<=h or l<=y<=h]
    if not hits:return 0,len(coords)
    return hits[0],hits[-1]+1

def predict(x,head):
    mu,scale,coef=head
    score=math.fsum(min(3.,max(-3.,(t-a)*s))*w for t,a,s,w in zip(x,mu,scale,coef,strict=True))
    return round(score,10)

def fallback(sample,coords,on,bounds):
    """areas() returns its first admissible entry. The 16-alternative cap leaves it intact."""
    state=sample[0]
    def window(start,end):return ((coords[start][0],coords[end-1][1]),)
    def candidates():
        yield window(0,len(coords))
        yield on
        for parts in bounds:
            for l,h in parts:yield window(l,h)
            for pos in range(len(parts)-1):yield window(parts[pos][0],parts[pos+1][1])
    for item in candidates():
        if not item:continue
        proposal=tuple(xm.proof.agree(item,state[1],state[5],2))
        if len(proposal)!=1:continue
        left,right=proposal[0]
        if 0<=left<=right and any(left<=a<=right or left<=b<=right for a,b in coords):
            return proposal
    return ()
def inputs81(sample,rec,g,w,h,bounds):
    coords,raw=rec[:2]
    n=len(coords);p0,p1=segment(coords,h)
    frac=avg([x[0] for x in raw])
    gate=margin(g)
    root=(p1-p0)/n
    base=(1.,gate,abs(gate),sample[1]-.70,root,w,root-w,p0/n,(n-p1)/n,
          math.log1p(n)/5.,frac,frac<=.25,frac*root,n<=20,n>=60,
          len(bounds[1])==1,math.log1p(len(bounds[0]))*.5,
          *(avg([r[j] for r in raw]) for j in (1,4,5,6,8,12,13)))
    cols=tuple(tuple(row[j] for row in raw) for j in (0,3,7,11))
    assert len(cols)==4 and all(len(c)==n for c in cols)
    avg_cols=[avg(c) for c in cols]
    gate_raw=[]
    for col,m in zip(cols,avg_cols,strict=True):
        top=max(col)
        peak=max(avg(col[a:b]) for a,b in bounds[0])
        gate_raw.extend((m,top,peak-m,m*(1-frac),gate*m))
    return pack(base+tuple(gate_raw))
def allowed(g,shift):
    return round(-abs(margin(g))+.80*shift,10)>.30
def gate81(answer,pair,sample,rec,op,g,w,on,h,previous,head,stats=None,trace=None):
    """h is XX on the active XP proposal. g is unshifted XM-12. previous is pre-sem_apply."""
    state=sample[0]
    if previous or op[0] in ('clear','add') or state[1][1] or state[1][2] or len(h)>1:return previous
    coords=rec[0]
    bounds=tuple(groups(answer,coords,pair[1],mode) for mode in (True,False))
    if not h:
        if stats is not None:stats['fallback_checked']+=1
        h=fallback(sample,coords,on,bounds)
        if not h:return ()
        if stats is not None:stats['fallback_available']+=1
    x=inputs81(sample,rec,g,w,h,bounds)
    shift=predict(x,head)
    decision=allowed(g,shift)
    if stats is not None:
        stats['gate']+=1
        stats['addition']+=int(decision)
        stats['addition_without_xp']+=int(decision and not on)
    if trace is not None:trace.update(x=x,h=h,delta=shift)
    return h if decision else ()
def _run(document,answer,model,stats=None,traces=None):
    if not isinstance(document,str) or not isinstance(answer,str):raise TypeError('Expected two strings')
    if tuple(model['recipe'])!=RECIPE:raise ValueError('Expected signed XGN-81 parameters')
    blocks,op,records=z.prep64(document,answer)
    old=[];result=[];channels=[]
    coding=None
    for (pair,events),rec in zip(blocks,records,strict=True):
        sample,ch=z.sample_channels(answer,pair,events,model);channels.extend(ch)
        g,w,off,on,possible,ae=z.observed(sample,pair[0]['coords'],op,model)
        if possible and coding is None:
            coding=z.code.evidence(document,answer)
            if stats is not None:stats['coding']+=1
        letters=j.inputs(sample,pair,model['tables'],g)[0][2]
        e,t,shift=correction(letters,model['letters'])
        gnew=g+.5*shift
        keep=active(gnew,g,w,possible,coding,model['xz'][1])
        if keep and g<.70 and ae:
            prev=ae
            h=()
        else:
            need=(keep and g>=.70) or (op[0] not in ('clear','add') and not sample[0][1][1] and not sample[0][1][2])
            h=z.localize(sample,rec,model,on) if need else ()
            prev=(ae if g<.70 else h) if keep else ()
        if stats is not None:
            stats['blocks']+=1;stats['ae_empty']+=int(not ae)
            stats['original_high']+=int(g>=.70);stats['possible']+=int(possible)
            stats['previous']+=int(bool(prev))
        record={} if traces is not None else None
        action=gate81(answer,pair,sample,rec,op,g,w,on,h,prev,model['gate81'],stats,record)
        if traces is not None:
            record.update(g=g,w=w,gnew=gnew,e=e,t=t,shift=shift,keep=keep,possible=possible,prev=prev,action=action)
            traces.append(record)
        old.extend(prev);result.extend(action)
    return xm.sem_apply(tuple(result),op),tuple(channels),xm.sem_apply(tuple(old),op)
def infer_features64(document,answer,model):
    return _run(document,answer,model)[:2]
def infer64(document,answer,model):
    return _run(document,answer,model)[0]
