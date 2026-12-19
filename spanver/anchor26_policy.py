"""Check the anchor against sentence support, local votes and estimated interval coverage."""
from .steady24_policy import previous
from .pivot_syntax import pieces
from .pivot_features import terms
from .support_windows import _HEADER
from .cross23_align import DENIAL,TRANS
from .shape25_surface import windows,overlap
import re
from statistics import mean

STEPS=['opening','closing','verify','refusal','seam','reinstate','focus','consensus']
def describe(a,d,z,prob,cov,prior):
    raw=previous(z,prior)
    choices=dict(initial=raw,changes={})
    if z['force'] or not a.strip():return choices
    x=tuple(raw[0] if raw else z['edge'][prior['edge']])
    n=len(a)
    d=_HEADER.sub(' ',d)
    vocab=set(terms(d))
    parts=[e for e in pieces(a,r'[^.!?;\n]+[.!?;]*') if e[1]-e[0]>=15]
    groups=[set(terms(d[l:h+1])) for l,h in pieces(d,r'[^.!?;\n]+[.!?;]*')]
    whole=set(terms(a))
    grid=windows(a)
    def evidence(y):
        q=set(terms(a[y[0]:y[1]+1]))
        total=max(1,len(q))
        return (len(q-vocab)/total,1-max((len(q&g) for g in groups),default=0)/total)
    def length(y):return y[1]+1-y[0]
    def support(y):
        novelty,spread=evidence(y)
        w=mean(overlap(y,t) for t in [z['lexical'],z['component']])
        return .4*novelty+.4*spread+.2*w
    b=mean([prob[40],z['b']]+[v[1] for v in cov])
    p=mean([prob[0],z['prior']]+[v[0] for v in cov])
    alt=choices['changes']
    if raw:
        if len(parts)>=2 and 2*length(x)>=n:
            for key,y in [('opening',parts[0]),('closing',parts[-1])]:
                if overlap(x,y)>=.5:continue
                start=key=='opening'
                boundaries=list(re.finditer(r'\S+',a))
                if start:
                    l=boundaries[0].start();h=next((m.end()-1 for m in boundaries if m.end()-l>=length(x)),n-1)
                else:
                    h=boundaries[-1].end()-1;l=next((m.start() for m in reversed(boundaries) if h+1-m.start()>=length(x)),0)
                dest=(l,h)
                if 2*length(dest)<n or overlap(dest,y)<.5:continue
                novelty,spread=evidence(y)
                idx=0 if start else 10
                other=10-idx
                agreement=sum([spread>=.45,novelty>=.25,prob[2+2*idx]>prob[2+2*other]+.012,
                               support(y)>support(x)+.035,overlap(y,z['component'])>=.5])
                if agreement>=2 and (start or len(parts)>2):alt[key]=[dest]
        if len(parts)<=1 and p<.40 and (z['frac']>.80 or b<.21) and not z['pure']:
            alt['verify']=[]
        local=[(tuple(t),v) for t,v in z['support'] if .10*n<=length(t)<.47*n]
        if local:
            t,v=max(local,key=lambda tv:.52*tv[1][0]+.18*tv[1][1]+.30*support(tv[0]))
            anchors=sum(overlap(t,r)>=.5 for r in [z['component'],z['lexical'],*parts])
            if anchors>=2 and overlap(t,x)<.5 and z['partial']>=b and support(t)>.31:
                alt['focus']=[t]
        return choices
    if a.strip().lower() in d.lower():return choices
    if z['pure']:
        denial=DENIAL.search(a)
        # Identify a refusal that repeats a tightly linked factual phrase.
        tails=terms(a[denial.end():]) if denial else []
        tail=[t for t in tails if not t.startswith(('информ','сведен','контекст','документ','данн'))]
        if len(tail)>=4 and sum(w in vocab for w in tail)>=.8*len(tail):
            if any(len(set(tail)&g)>=.8*len(set(tail)) for g in groups):alt['refusal']=[(0,n-1)]
        return choices
    if len(parts)>=2 and len(whole)>=12:
        # An extra assertion inserted between otherwise nearly verbatim source passages.
        src=' '+' '.join(terms(d))+' '
        def seen(t):
            w=terms(a[t[0]:t[1]+1])
            return sum((' '+' '.join(w[j:j+3])+' ') in src for j in range(len(w)-2))/max(1,len(w)-2)
        high=max(map(seen,parts))
        y=min(parts,key=seen)
        if high>=.64 and seen(y)<=.26 and length(y)>=.16*n and len(terms(a[y[0]:y[1]+1]))>=5:
            alt['seam']=[y]
    if z['same']:return choices
    if p>=.48 and prob[0]>.44 and (z['admitted'] or z['margin']>-.035) and max(prob[2::2])>.34:
        alt['reinstate']=[x]
    if z['admitted'] and z['rate']['first']>=.99 and z['votes']>.5 and b>.22:
        alt['consensus']=[x]
    return choices
def apply(profile,steps):
    for key in steps:
        if key in profile['changes']:return profile['changes'][key]
    return profile['initial']
