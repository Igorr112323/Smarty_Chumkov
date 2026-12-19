"""Choose the shortest phrase with a supported match. Never receives labels or document IDs."""
from .cross23_join import clip
from .cross23_policy import analyze
from .cross23_focus import classify
from .claim_policy import overlap
import math,re
import numpy as np

def build(a,p,post,cond,word):
    if p['forced']:return dict(force=p['forced'])
    f=classify(a,p,post,cond)
    r=analyze(a,p,post)
    original=r['orig'];n=len(a)
    txt=[(m.start(),m.end()-1) for m in re.finditer(r'\S+',a)] or [(0,n-1)]
    head,tree,tokens,lr=word
    tokens=np.array(tokens);loc=np.array(lr).mean(1)
    short=[(tuple(q),y) for q,y in cond[2] if .03<=(q[1]-q[0]+1)/n<.50]
    proposals=[tuple(q) for q,y in post if 2*(q[1]-q[0]+1)>=n]
    assignments={tuple(q):y for q,y in post}
    def mass(q):
        on=(loc>=q[0])&(loc<=q[1])
        if not on.any():return 0.
        return float(tokens[on,0].mean()-(tokens[~on,0].mean() if (~on).any() else 0.))
    def localscore(entry):
        q,(u,v)=entry
        y=assignments.get(q,[0.,0.,0.])
        return [.6*u+.4*v,.50*y[1]+.50*y[2],mass(q),
               .5*overlap(q,p['short'][0])+.5*overlap(q,p['local']['region'])]
    if not short:short=[(original,[0.,0.])]
    cls=np.array([localscore(x) for x in short])
    committee=[short[int(k)][0] for k in cls.argmax(0)]
    w=cls@np.array([.42,.24,.23,.11])
    total=np.exp(10*(w-w.max()))
    total=total/total.sum()
    q=np.asarray([x for x,y in short]);u,v=q.T
    def agree(x):
        hits=np.maximum(0,np.minimum(x[1],v)-np.maximum(x[0],u)+1)
        same=2*hits>=np.maximum(x[1],v)-np.minimum(x[0],u)+1
        votes=sum(overlap(x,y)>=.5 for y in committee)
        return float(.56*(total@same)+.44*votes/4),votes
    choice=max((x for x,y in short),key=lambda x:agree(x)[0])
    certainty,count=agree(choice)
    b=.52*f['broad']+.24*head[1]+.24*tree[2]
    s=.52*f['narrow']+.24*head[2]+.24*tree[1]
    broad=.80*b+.20*p['sty'][1]
    votes=[original,tuple(f['edges']['bayes']),tuple(f['edges']['dual']),tuple(p['proposed'])]
    # A word interval of at least half the answer can match either a complete label
    # or a local mark. Reward overlap under an ensemble of location distributions.
    choices=list(proposals)+votes
    right=[y for x,y in txt]
    for width in [.50,.6,.7,.80]:
        for fraction in [0,.25,.50,.75,1.]:
            beg=min((1-width)*n,max(0.,(choice[0]+choice[1])/2-width*n/2))
            l=max((x for x,y in txt if x<=beg*(1-fraction)+fraction*original[0]),default=0)
            h=next((z for z in right if z-l+1>=width*n),n-1)
            choices.append((l,h))
    choices=list(dict.fromkeys(x for x in choices if 0<=x[0]<=x[1]<n and 2*(x[1]+1-x[0])>=n)) or [original]
    def rate(x):
        fraction=(x[1]+1-x[0])/n
        on=(loc>=x[0])&(loc<=x[1])
        value=float((tokens[on,1]-.35).sum()/len(tokens))
        cover,c=agree(x)
        support=sum(overlap(x,lr) for lr in votes)/4
        return (cover,c,fraction,value,support)
    measures={x:rate(x) for x in choices}
    def pick(price,prior):
        def score(k):
            cover,c,frac,gain,trust=measures[k]
            return s*cover+prior*trust+.3*gain+frac*(b-price)
        return max(choices,key=score)
    best=pick(.36,.10)
    low=pick(.46,.16)
    clean=pick(.40,.30)
    strong=pick(.31,.23)
    wide=f['edges']['bayes']
    shrink=best if agree(best)[1]>=2 and agree(best)[0]>agree(original)[0]+.12 else original
    switch=count>=3 and s*certainty>1.15*b
    priors=[f['broad'],head[1],tree[2],p['sty'][1]]
    odds=[f['narrow'],head[2],tree[1],p['sty'][2]]
    signs=sum(x>y for x,y in zip(odds,priors))
    joint=choice if count>=3 and signs>=3 else shrink
    def trim(x,cut):
        if broad>=cut or (x[1]-x[0]+1)<.60*n:return x
        shorter=[q for q in choices if q[1]-q[0]<.61*n and agree(q)[0]+.02>=agree(x)[0]]
        return max(shorter,key=lambda q:overlap(q,x)+.2*measures[q][0],default=x)
    edges=dict(original=original,protect=shrink,flex=best,consensus=joint,adjust=clean,short=low,broad=strong,
       local=choice if switch else shrink,bayes=wide,unanimous=choice if count==4 and signs>=2 else original,
       preserve=trim(shrink,.29),cautious=trim(wide,.25),moderate=trim(wide,.32),fast=trim(wide,.38),
       anchor=trim(original,.29),shift=shrink if p['safe'] else clean)
    old=r['logits']['mixed'];margin=clip(p['margin'])
    new=f['ratings']['discount']
    pos=.50*head[0]+.50*(1-tree[0])
    anyp=(.35*pos+.35*f['ratings']['prob']+.30*p['sty'][0])
    match=b+s*certainty-.3
    agreement=sum([pos>.36,f['ratings']['prob']>.36,r['strength']>.35,p['local']['positive']>.38,
                   p['sty'][0]>.38])
    dissent=min(pos,f['ratings']['prob'],r['strength'])
    # Abstain if the secondary experts strongly contradict the answer gate.
    veto=max(0.,.24-dissent)
    bonus=max(0.,match) if agreement>=4 else 0.
    votes=p['votes']-.5
    ratings=dict(old=old,consensus=new,expand=new+.25*bonus,reject=new-.50*veto,
        joint=new+.4*(bonus-veto),veto=old-veto,proof=.75*new+.25*match,
        count=new+.025*(agreement-2),boost=old+.12*float(agreement>=4)-.1*float(agreement<=1),
        limited=old+.15*max(0.,anyp-.35)-.15*veto,
        stack=.55*old+.20*(anyp-.35)+.25*match,robust=.45*new+.35*old+.20*(p['floor']+.1),
        gate=margin+.20*bonus-.65*veto,median=float(np.median([old,new,anyp-.35,match,margin])),
        original=old+.18*votes)
    return dict(force=None,ratings=ratings,edges=edges)
