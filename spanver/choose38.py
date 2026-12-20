"""Pure deterministic local decoding. Inputs are numeric model outputs and original offsets."""
import math


def choose(pair,local,full,boxes,policy='auto',weight=.5,gate=0,scale=1.):
    any_error,whole,coverage,many,short=pair
    # Independent claim head estimates the chance of boundary agreement,
    # projected fraction in error and a localized issue conditional on context.
    scored=[]
    for k,(u,b) in enumerate(zip(local,boxes)):
        hit,overlap,isolated,dense,partial=u
        extent=(b[1]-b[0]+1)/max(1,full[1]-full[0]+1)
        q=hit*(1.-weight)+weight*(.55*overlap+.45*isolated)
        scored.append((float(q),int(k),extent))
    assert scored
    scored.sort(key=lambda t:(-t[0],t[1]))
    q,k,extent=scored[0]
    w=whole*(1.-weight)+coverage*weight*.80
    blend=float(.75*any_error+.15*coverage+.10*max(q,w))
    if policy=='whole' or len(boxes)==1:
        return float(any_error if policy=='whole' else blend),[full]
    if policy=='unit':
        return q,[boxes[k]]
    if policy=='minimal':
        return blend,[boxes[k]if q>w*scale else full]
    if policy=='auto':
        local_hit=(q>w*scale and (coverage<.45 or extent>=.48))
        return blend,[boxes[k] if local_hit else full]
    if policy=='concentrated':
        length_balance=coverage/max(.01,any_error)
        local_hit=length_balance<scale or (extent>=.50 and q>.24)
        return blend,[boxes[k] if local_hit else full]
    if policy=='multispan':
        selected=sorted(boxes[t]for v,t,_ in scored if v>=max(gate,q*.67))
        if len(selected)>=2 and (many>.08 or q>w*scale):
            return max(blend,q*.96),selected
        return max(blend,q*.85),[boxes[k] if q>w*scale else full]
    raise ValueError(policy)
