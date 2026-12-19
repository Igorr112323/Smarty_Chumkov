"""An answer can save the same precision error but incur a different token cost."""
import math,re
from .cross23_consensus import build
from .cross23_align import DENIAL
from .claim_policy import overlap

def profile(a,p,post,cond,word,gate):
    z=build(a,p,post,cond,word)
    if z['force']:return z
    e=z['edges'];r=z['ratings']
    x=e['short']
    words=[(m.start(),m.end()-1) for m in re.finditer(r'\S+',a)] or [(0,len(a)-1)]
    n=len(a)
    def length(q):return q[1]-q[0]+1
    j=sum(l>=x[0] and h<=x[1] for l,h in words)
    prior,tree,ranking=cond
    g,f,tokens,lr=word
    support=(g[0]+1-f[0]+prior[0]+1-tree[0])*.25
    broad=(g[1]+f[2]+tree[2]+prior[2])*.25
    inside=[v[1] for v,(l,h) in zip(tokens,lr) if l>=x[0] and h<=x[1]]
    token=sum(inside)/max(1,len(inside))
    # Shorten towards a supported term, keeping half the answer for a plausible global mark.
    def fit(q,frac):
        want=math.ceil(n*frac)
        if length(q)<=want:return q
        y=(q[0]+q[1])/2
        ws=[(.15+v[1],(l+h)/2) for v,(l,h) in zip(tokens,lr) if l>=q[0] and h<=q[1]]
        if ws:y=.6*y+.4*sum(w*t for w,t in ws)/sum(w for w,t in ws)
        candidates=[]
        stop=0
        for start,end in words:
            if start<q[0] or start+want-1>q[1]:continue
            while stop<len(words) and words[stop][1]-start+1<want:stop+=1
            if stop<len(words) and words[stop][1]<=q[1]:
                h=words[stop][1]
                candidates.append((abs((start+h)/2-y)+.7*(h-start+1-want),(start,h)))
        return min(candidates)[1] if candidates else q
    trust=.46*broad+.24*token+.20*p['sty'][1]+.10*p['full'][0]
    reliable=r['count']>.02 and overlap(x,e['original'])>.6
    minimum=fit(x,.50)
    def reduce(cut):return minimum if trust<cut else x
    edges=dict(original=x,half=minimum,protect=reduce(.31),middle=reduce(.39),hard=reduce(.48),
       flex=fit(x,max(.50,.50+1.75*(trust-.30))),guarded=x if reliable else minimum,
       cap=fit(x,.59),ladder=fit(x,.52 if trust<.36 else .70),
       balance=reduce(.32) if reliable else fit(x,.52))
    size=math.sqrt(max(1,j)/30)
    margin=r['count']
    agreement=overlap(x,e['original'])
    denial=float(bool(DENIAL.search(a)))
    veto=1.-support
    # Scores are absolute margins. A lower score means earlier removal from the parent selection.
    expense=size**2*(1.-token)
    gap=margin-gate
    ratings=dict(basic=gap,cost=gap-.075*expense,linear=gap-.065*size**2,
        residual=gap-.125*expense,weak=gap-.10*size*veto,agree=gap+.10*(agreement-.65),
        gate=gap-.18*(1.-support),presence=support,token=token,broad=broad,
        conservative=min(gap,trust-.25),price=gap/max(.10,expense),density=gap/max(.1,size),
        risk=gap/max(.1,expense**2),tokenrisk=(trust+.25*gap)/max(.5,size),
        uncertainty=gap+.2*trust-.075*size,abstain=gap-.11*denial,
        check=gap+.2*trust+.05*(support-.35)-.055*expense,
        expert=r['proof']+.15*trust-.08*size,rank=gap+.14*(p['sty'][0]-.35)-.08*expense)
    return dict(force=None,selected=margin>=gate,ratings=ratings,edges=edges)
def emit(z,cfg):
    if z['force']:return z['force']
    if not z['selected'] or z['ratings'][cfg['signal']]<cfg['cut']:return []
    return [z['edges'][cfg['edge']]]
