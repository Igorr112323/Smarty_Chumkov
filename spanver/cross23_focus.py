"""Use conditional placement and a separate broad-error probability to set the interval."""
from .claim_policy import overlap
from .cross23_policy import analyze
from .cross23_join import nearest,clip
from .pivot_syntax import clean,pieces
import math,re

def classify(a,p,post,pred):
    if p['forced']:return dict(force=p['forced'])
    r=analyze(a,p,post)
    prior,tree,rank=pred
    n=max(1,len(a));words=[(m.start(),m.end()-1) for m in re.finditer(r'\S+',a)]
    evidence={tuple(l):v for l,v in post}
    candidates=[(tuple(t),v) for t,v in rank if 2*(t[1]-t[0]+1)<n and t[1]-t[0]+1>=10]
    orig=r['orig']
    if not candidates:candidates=[(orig,[0.,0.])]
    def quality(item):
        lr,(q,x)=item
        score=evidence.get(lr,[0.,0.,0.])
        return .47*q+.20*x+.14*score[1]+.09*score[2]+.06*overlap(lr,p['short'][0])+.04*overlap(lr,p['local']['region'])
    winner=max(candidates,key=quality)
    loc=winner[0];peak=quality(winner)
    broad=.5*(prior[2]+tree[2])
    narrow=.5*(prior[1]+tree[1])
    present=.5*(1-tree[0]+prior[0])
    ratio=narrow/max(1e-10,narrow+broad)
    joint=.60*ratio+.40*peak
    guesses=sorted(candidates,key=quality,reverse=True)[:10]
    mass=[(x,math.exp(14.*(quality((x,v))-peak))) for x,v in guesses]
    den=sum(w for x,w in mass)
    def cover(x):return sum(w for y,w in mass if overlap(x,y)>=.5)/den
    short=max((x for x,v in guesses),key=lambda x:cover(x)+.3*quality((x,next(v for t,v in guesses if t==x))))
    def length(x):return (x[1]-x[0]+1)/n
    # A wide prediction can cover both alternatives if it shares a majority of a likely local claim.
    def score(x):return broad*int(2*(x[1]+1-x[0])>=n)+narrow*cover(x)+.035*overlap(x,orig)
    broad_choices=[x for x in [orig,r['bayes'],tuple(p['proposed']),tuple(p['best'][0])]+[
        tuple(t) for t,v in rank if (2*(t[1]+1-t[0])>=n)] if length(x)>=.5]
    def aligned(x,k):
        if not words:return x
        locmid=(short[0]+short[1])/2
        size=max(math.ceil(.5*n),x[1]+1-x[0])
        offset=max(0,min(n-size,locmid-size*.5))
        u=(1-k)*x[0]+k*offset
        return nearest(words,u,u+size-1)
    proposals=[aligned(orig,k) for k in (.5,1.)]+broad_choices
    dual=max(proposals,key=score)
    new=dual if cover(dual)>cover(orig)+.08 else orig
    def extend(x,k):
        if not words:return x
        return nearest(words,x[0]*(1-k),x[1]+k*(n-1-x[1]))
    def adjust(x):
        if length(x)<.49:return x
        u=max(.0,min(1.,(broad-.2)*2.3))
        return extend(x,.45*u)
    edges=pieces(a,r'[^,;:\n.!?]+[,;:.!?]*')
    fixed=clean(a,new,edges,words,'phrase','right')
    bound={'old':orig,'dual':new,'clause':fixed,'partial':short if joint>.55 else new,
           'hard':loc if ratio>.65 and peak>.40 else orig,'expand':adjust(new),
           'expanded':adjust(orig),'whole':(0,n-1) if broad>.45 else new,
           'mid':aligned(orig,.5),'base':tuple(p['proposed']),
           'safe':short if narrow>broad and peak>.60 else orig,
           'bayes':max([short,loc,orig,dual],key=score)}
    for label,x in [('dual',new),('old',orig)]:
        for t in (.55,.65,.75):
            bound[label+'-'+str(t)]=short if joint>t and overlap(loc,p['short'][0])>=.5 else x
    q=clip(p['margin']);g=clip(p['med']);u=present-.35;b=broad-.25
    s=r['logits']['mixed'];own=score(orig);match=score(dual)
    rates=dict(prob=present,odds=broad+peak*narrow,hit=match,prior=.5*q+.5*u,
       combo=.65*q+.35*b,actual=.65*s+.35*u,discount=.7*s+.3*(max(match,peak*narrow)-.25),
       back=.5*s+.5*(narrow*peak+broad-.33),broad=.6*s+.4*b,
       robust=.5*s+.25*u+.25*(p['floor']+.10),blend=.4*s+.4*b+.2*clip(p['prior']),
       rescue=s+.60*narrow*peak-.3*max(.0,.25-present),classify=.35*g+.35*s+.30*u,
       confirm=min(q,2*(present-.32)),restore=max(s,.8*(match-.4)),relative=s+.15*(cover(new)-cover(orig)),
       protected=.45*s+.35*(r['strength']-.35)+.2*(own-.25))
    return dict(force=None,edges=bound,ratings=rates,broad=broad,narrow=narrow,peak=peak,ratio=ratio,cover=cover(new))
def emit(z,cfg):
    if z['force']:return z['force']
    return [z['edges'][cfg['edge']]] if z['ratings'][cfg['signal']]>=cfg['cut'] else []
