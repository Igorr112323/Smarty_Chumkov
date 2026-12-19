"""Token evidence, word-bounded candidate placement and response-level voting."""
from .claim_policy import overlap
from .pivot_syntax import clean,pieces
from .pivot_features import terms
from .cross23_align import TRANS
import numpy as np
import re,math

def evidence(a,d,z,pred):
    if z['force']:return z
    n=len(a);words=[(m.start(),m.end()-1) for m in re.finditer(r'\S+',a)] or [(0,n-1)]
    head,other,word,lr=pred
    rating=z['rate'];old=tuple(z['edge']['original'])
    m=.56*np.asarray(head)+.44*np.asarray(other)
    positive,broad,part=map(float,m)
    b=.52*broad+.48*z['b'];s=.52*part+.48*z['partial']
    odds=s/max(1e-6,b+s)
    loc=np.array(lr).mean(1)
    v=np.asarray(word).ravel()
    assert len(v)==len(loc)
    # Multi-granularity intervals bounded by complete words.
    lines=pieces(a,r'[^;.!?\n]+[;.!?]*')
    parts=pieces(a,r'[^,;:.!?\n]+[,;:.!?]*')
    ranked=[(tuple(q),p) for q,p in z['support']]
    answer=set([old,tuple(z['edge']['end0.22']),tuple(z['edge']['clause-phrase-right'])])
    answer.update(q for q,_ in ranked)
    answer.update(lines);answer.update(parts)
    answer.update((l,n-1) for l,h in parts)
    answer.update((0,h) for l,h in parts)
    for k in range(len(parts)):
        for j in [1,2,3]:
            if k+j<len(parts):answer.add((parts[k][0],parts[k+j][1]))
    ends=np.array([h for l,h in words]);starts=np.array([l for l,h in words])
    for width in (.14,.23,.32,.43,.50,.61,.76):
        ix=np.searchsorted(ends,starts+math.ceil(n*width)-1)
        for i,j in enumerate(ix):
            if j<len(words):answer.add((int(starts[i]),int(ends[j])))
    qs=sorted((l,h) for l,h in answer if 0<=l<=h<n)
    if not qs:qs=[(0,n-1)]
    l,h=np.asarray(qs).T
    frac=(h+1-l)/n
    xl=np.searchsorted(loc,l);xr=np.searchsorted(loc,h+1)
    weight=np.r_[0,np.cumsum(v)]
    avg=(weight[xr]-weight[xl])/np.maximum(1,xr-xl)
    outside=(weight[-1]-weight[xr]+weight[xl])/np.maximum(1,len(v)-xr+xl)
    def iou(q):
        return np.maximum(0,np.minimum(h,q[1])-np.maximum(l,q[0])+1)/(np.maximum(h,q[1])-np.minimum(l,q[0])+1)
    natural=set(lines+parts)
    linguistic=np.array([q in natural for q in qs],float)
    sharp=(avg-outside)*np.minimum(1.,(xr-xl)/6)
    sem=.52*sharp+.28*avg+.075*linguistic+.07*iou(z['lexical'])+.055*iou(z['component'])
    if ranked:
        current=sorted(ranked,key=lambda t:.72*t[1][0]+.28*t[1][1],reverse=True)[:6]
        locscore=sum(iou(q)*(.72*w[0]+.28*w[1]) for q,w in current)/len(current)
    else:locscore=0.
    score=sem+.29*locscore+.055*np.minimum(1,frac/.30)
    small=(frac<.50)&(h-l>=8)&(xr-xl>=2)
    if not small.any():small=np.ones(len(qs),bool)
    def choose(sc,mask):
        return int(np.argmax(np.where(mask,sc,-1e6))) if mask.any() else qs.index(old)
    index=choose(score,small);q=qs[index];peak=float(score[index]);y=choose(sem,small)
    pick=qs[y];wide=frac>=.50
    common=iou(q)
    anch=iou(old)
    def place(width):
        mix=.27*score+.23*common+.28*(common>=.5)+.24*anch-.85*np.abs(width-frac)
        return qs[choose(mix,wide)]
    fit=place(.50);preserve=place((old[1]+1-old[0])/n)
    cover=preserve if overlap(preserve,q)>=.5>overlap(old,q) else old
    reliable=float(odds+.42*sharp[index]+.10*(overlap(q,pick)>=.50))
    strong=max(overlap(q,z['lexical']),overlap(q,z['component']))
    bounds=dict(z['edge'])
    bounds.update(preserve=cover,half=fit,focus=place(min(.92,.50+max(0.,b-.24)*1.5)),
        conditional=q if reliable>.68 else cover,
        contrast=pick if odds>.38 and sharp[y]>.32 else old,
        endorsed=q if reliable>.60 and strong>=.5 else old,
        joint=q if reliable>.58 else fit if b<.27 else old,
        suspect=q if s>b and peak>.42 else old)
    for cut in (.46,.57,.78):
        bounds['posterior'+str(cut)]=q if reliable>cut else tuple(z['edge']['end0.22'])
    # Use the whole answer probability and the chance of localizing an error separately.
    previous=rating.get('soft',0.)
    vote=rating.get('first',0.)
    alive=z['admitted']
    base=(.67*previous+.33*vote) if alive else -.25
    strength=b+s*min(1.,peak*1.7)
    a0=.55*positive+.45*z['prior']
    norm=max(-.4,min(.4,z['margin']))
    union=.4*a0+.35*z['topic']+.25*z['claim']
    m1=positive-.35;m2=strength-.27;m3=union-.36
    deny=float(z['pure']);short=float(n<170)
    scores=dict(soft=previous if alive else -2.,first=vote if alive else -2.,
        basic=base,lexical=norm,contrast=positive,wide=broad,hit=strength,
        semantic=.50*m1+.50*m2,ensemble=.52*base+.48*m1,boost=base+.6*m2,
        agree=.55*base+.35*m2+.10*norm,
        guard=base+.5*m3-.15*deny,cross=.2*base+.45*m1+.35*m2-.09*deny,
        length=base+.35*m2-.16*short,context=base+.35*m1-.11*deny,
        recover=max(.68*base+.32*m2,m2+.24*union),trust=.45*norm+.3*m2+.25*m3,
        merge=.32*base+.25*m3+.20*m1+.23*m2-.12*deny,
        disjoint=max(.5*base+.5*m1,m2+.20*peak),signal=union+.12*peak)
    return dict(force=None,edges=bounds,ratings=scores,identical=z['same'],pure=z['pure'],
        short=q,loc=pick,confidence=reliable,peak=peak,prob=a0,b=b,s=s,sharp=float(sharp[index]),
        strong=strong,avg=float(avg[index]),admitted=alive)

def emit(x,cfg):
    if x['force']:return x['force']
    if cfg['veto']=='identical' and x['identical']:return []
    if cfg['veto']=='denial' and x['pure']:return []
    return [x['edges'][cfg['edge']]] if x['ratings'][cfg['signal']]>=cfg['cut'] else []
