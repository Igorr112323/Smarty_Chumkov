"""Only trim a selected region along contiguous, naturally occurring claim boundaries."""
import re
from .claim_inference import claims
from .prec_context import WORD,roots,FILTER
from .swap_policy import overlap

def units(a,d,cells,nli):
    words=WORD.findall(FILTER.sub('',d).casefold())
    whole=set(roots(words));raw=set(words)
    out=[]
    if not cells:
        return out
    for l,h,t in claims(a):
        if len(t)<12:
            continue
        j=max(range(len(cells)),key=lambda k:overlap(cells[k]['lr'],(l,h)))
        r=cells[j]
        if overlap(r['lr'],(l,h))<.5:
            continue
        near,wide,weak=nli[j]
        tokens=WORD.findall(t)
        raw_words=[x.casefold() for x in tokens]
        stems=set(roots(raw_words))
        absent=len(stems-whole)/max(1,len(stems))
        names={x.casefold()[:5] for x in tokens[1:] if x[0].isupper() and len(x)>=4}
        digits={x for x in tokens if x.isdigit()}
        novelty=min(1.,.6*len(digits-raw)+.36*len(names-whole))
        lexical=.6*absent+.4*novelty
        missed=.7*(1-max(near,wide))+.3*max(0.,weak-max(near,wide))
        semantic=.55*r['hit']+.45*missed
        local=.35*r['loc']+.35*r['evidence']+.30*r['semantic']
        out.append((l,h,dict(lexical=lexical,semantic=semantic,
            agreement=(lexical+semantic+local)/3,pressure=.35*lexical+.35*semantic+.3*r['r'])))
    return out

def localize(seq,pred,mode,depth):
    if len(pred)!=1:
        return None
    l,h=pred[0]
    parts=[(u,v,x[mode]) for u,v,x in seq if l<=u and v<=h]
    if len(parts)<2:
        return None
    peak=max(range(len(parts)),key=lambda j:parts[j][2])
    value=parts[peak][2]
    a=b=peak
    while a>0 and parts[a-1][2]>=value-depth:
        a-=1
    while b+1<len(parts) and parts[b+1][2]>=value-depth:
        b+=1
    if not a and b+1==len(parts):
        return None
    inside=sum(x[2] for x in parts[a:b+1])/(b-a+1)
    outer=[x[2] for x in parts[:a]+parts[b+1:]]
    margin=inside-.65*max(outer)-.35*sum(outer)/len(outer)
    return margin,[(parts[a][0],parts[b][1])]
