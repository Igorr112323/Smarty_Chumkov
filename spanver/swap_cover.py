"""Shorten a broad prediction, preserving IoU >= 1/2 against its full original interval."""
from .claim_policy import overlap

def alternatives(answer,seq,cells,pred):
    if len(pred)!=1 or not seq:
        return []
    lo,hi=pred[0]
    if lo!=0 or hi!=len(answer)-1:
        return []
    universe={r['lr'] for r in cells}
    starts={lo};ends={hi}
    for l,h,features in seq:
        starts.add(l);ends.add(h)
    # Only consecutive whole claims, plus pre-existing grid intervals.
    choices=universe.union((l,h) for l in starts for h in ends if l<h)
    keep=[]
    for l,h in sorted(choices):
        fraction=(h-l+1)/len(answer)
        if not (.5<=fraction<.96 and lo<=l<=h<=hi):
            continue
        mass=tail=0.
        inner=[0.,0.,0.]
        outer=[0.,0.,0.]
        for left,right,s in seq:
            nx=max(0,min(h,right)-max(l,left)+1)
            dx=right-left+1-nx
            mass+=nx
            tail+=dx
            for i,k in enumerate(('semantic','lexical','agreement')):
                inner[i]+=nx*s[k];outer[i]+=dx*s[k]
        if min(mass,tail)<=0:
            continue
        loc=[a/mass-b/tail for a,b in zip(inner,outer)]
        # The displacement penalty discourages crossing a supported sentence.
        anchor=max((r for r in cells if r['lr']!=pred[0]),
                   key=lambda r:overlap(r['lr'],(l,h)),default=None)
        nearby=0. if anchor is None else overlap(anchor['lr'],(l,h))*(anchor['evidence']-.44)
        quality=dict(semantic=loc[0],agreement=loc[2],lexical=loc[1],blend=.75*loc[2]+.25*nearby,
                     position=loc[2]+.10*(l-(hi-h))/len(answer))
        keep.append(((l,h),fraction,(l,h) in universe,quality))
    return keep

def proposal(options,mode,grid,minimum):
    result=None
    for lr,ratio,on_grid,x in options:
        if ratio<minimum or grid and not on_grid:
            continue
        score=x[mode]-.22*(ratio-minimum)
        if result is None or score>result[0]:
            result=score,[lr]
    return result

def decide(options,pred,cfg):
    item=proposal(options,cfg['mode'],cfg['grid'],cfg['minimum'])
    return item[1] if item and item[0]>=cfg['cut'] else pred
