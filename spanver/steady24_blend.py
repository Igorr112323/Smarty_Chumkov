"""Document and boundary voting, with exactly one source view of the current fold."""
from statistics import mean,median
import math,re
from .claim_policy import overlap
from .pivot_syntax import clean,pieces
from .pivot_features import terms
from .support_windows import _HEADER
from .cross23_align import DENIAL,TRANS

def combine(a,d,z,group):
    if z['force']:return z
    n=len(a)
    words=[(m.start(),m.end()-1) for m in re.finditer(r'\S+',a)] or [(0,n-1)]
    sentences=pieces(a,r'[^;.!?\n]+[;.!?]*')
    clauses=pieces(a,r'[^,;:.!?\n]+[,;:.!?]*')
    anchors=[tuple(x['short']) for x in group]+[tuple(x['loc']) for x in group]
    votes=anchors+[tuple(z['lexical']),tuple(z['component'])]
    def agree(q):
        return mean(.65*int(overlap(q,y)>=.50)+.35*overlap(q,y) for y in votes)
    fav=max(votes,key=agree)
    seen=agree(fav)
    def av(k):return mean(t[k] for t in group)
    def values(k):return [t['ratings'][k] for t in group]
    broad=av('b');partial=av('s');prob=av('prob')
    sharp=av('sharp')
    ratio=partial/max(.0001,broad+partial)
    suspect=.40*seen+.22*sharp+.38*ratio
    top=tuple(z['edge']['end0.22']);old=tuple(z['edge']['original'])
    # Preserve a possible whole-answer hit when moving a long interval.
    pool=list(dict.fromkeys([top,old]+[tuple(x['edges'][k]) for x in group for k in ('preserve','half','focus','shared')]))
    wide=[q for q in pool if 2*(q[1]-q[0]+1)>=n] or [top]
    def geom(x):
        return mean(overlap(x,q) for q in pool)+.38*agree(x)
    middle=max(wide,key=geom)
    hit=max(wide,key=agree)
    safe=hit if agree(hit)>agree(top)+.12 else top
    phrase=clean(a,fav,clauses,words,'phrase','both')
    align=min(sentences+[fav],key=lambda t:-(.85*overlap(t,fav)+.15*agree(t)))
    local=max([fav,phrase,align],key=agree)
    source=set(terms(_HEADER.sub(' ',d)))
    def novelty(x):
        tokens=terms(a[x[0]:x[1]+1])
        return sum(t not in source for t in tokens)/max(1,len(tokens))
    flat=novelty(fav)-novelty(a_part(a,fav))
    strong=seen>.60 and ratio>.40 and sharp>.15
    anchorscore=suspect+.10*max(0.,flat)
    gains=mean(agree(q) for q in [middle,safe])
    edges=dict(z['edge'])
    edges.update(average=middle,share=safe,forced=hit,decide=local if strong else safe,
          breakaway=local if suspect>.54 and sharp>.18 else middle,
          phrase=phrase if seen>.66 and ratio>.42 else old,
          risk=middle if prob>.40 else safe,
          atomic=fav if strong and agree(safe)<.3 else top,
          fallback=old if broad>.40 else middle)
    for threshold in (.42,.50,.58,.66):
        edges['mark'+str(threshold)]=fav if anchorscore>=threshold and agree(safe)<.36 else safe
    # Long, literal copies and terse statements of missing evidence are reliability signals.
    yes=float(z['admitted']);deny=float(z['pure'])
    m=median(values('contrast'));gate=z['rate'].get('first',0.)
    panel=z['rate'].get('soft',0.)
    jury=(panel+gate)/2 if yes else -.25
    certainty=prob+.34*partial*seen-.15*deny
    opportunity=mean(values('hit'))+.4*partial*seen
    demand=1.-z['frac']
    check=(z['style']+z['topic']+m)/3
    bonus=max(0.,anchorscore-.5)
    signal=mean(values('boost'))
    rates=dict(ordinary=jury,vote=median(values('ensemble')),high=max(values('ensemble')),
        low=min(values('ensemble')),contrast=m,probability=certainty,
        clipped=median(values('merge')),average=mean(values('signal')),
        lexical=mean(values('agree'))+.2*demand,prior=opportunity,
        joint=signal+.4*bonus-.22*deny,
        promote=max(jury,check+.25*bonus-.08),confirmed=.5*jury+.5*(opportunity+.15*seen),
        recovery=.38*jury+.32*certainty+.30*(check+bonus),top=panel+.40*opportunity,
        flat=gate+.35*prob-.1*deny,flex=gate+.25*demand+.25*bonus-.18*deny,
        soft=.5*panel+.5*prob-.14*deny,literal=jury+.10*demand-.13*deny,
        peak=opportunity+.32*av('peak')-.13*deny,
        evidence=(m+prob+opportunity)/3+.15*bonus-.10*deny,
        globalvote=median([jury,prob,check,opportunity,z['style']]),
        shared=.55*panel+.20*mean(values('boost'))+.25*opportunity,
        agreement=jury+.25*partial*gains+.25*bonus-.08*deny)
    return dict(force=None,ratings=rates,edges=edges,pure=z['pure'],identical=z['same'],short=fav,
                local=local,focus=safe,confidence=anchorscore,consensus=seen,prob=prob,
                broad=broad,partial=partial,sharp=sharp,unique=flat)
def a_part(a,q):
    return (0,q[0]-1) if q[0]>len(a)-q[1]-1 else (q[1]+1,len(a)-1)
