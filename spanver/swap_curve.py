"""Interpolate two calibrated operating points. A single example never needs a test cohort."""
from .swap_policy import active
from .swap_guard import select

def straight(cells,w):
    if not cells:
        return None
    if w==0:
        return active(cells)
    return max(cells,key=lambda r:(1-w)*r['rank0']+w*r['other'])

def proposal(z,cells,base,opts,mode,w):
    if not cells or z['direct'] is not None:
        return None
    r=straight(cells,w)
    score=(1-w)*r['margin']+w*r['other']
    if mode=='mix':
        return score,r['lr']
    best=active(cells)
    if mode in ('length','clean','unanimous','evidence','budget','corroborate'):
        safe=select(cells,opts,[best['lr']],dict(mode='same_count',edge=0.))
        lr=safe[0]
        top=max(cells,key=lambda s:s['other'])
        endorsed=top['other']>=0
        # The high-recall expert can vouch for the response independently of the chosen boundary.
        status=best['margin']
        support=min(.24,max(-.30,top['other']))
        score=(1-w)*status+w*support
        if mode=='length':
            score-=.075*best['cost']
        elif mode=='clean':
            score+=.045*(best['signals']-2)
        elif mode=='unanimous':
            score-=.12*int(not endorsed or best['signals']<2)
        elif mode=='evidence':
            score+=.27*(best['evidence']-.52)
        elif mode=='budget':
            score+=.045*(best['signals']-2)-.12*best['cost']
        elif mode=='corroborate':
            # Keep marginal candidates only when two extra checks agree.
            if base:
                score=status-.125*int(best['signals']<2)
            else:
                score=status+w*.23 if endorsed and best['signals']>=2 and best['words']<=50 else -1.
        return score,lr
    raise ValueError(mode)

def decode(base,pred,cut):
    if pred is None:
        return base
    return [pred[1]] if pred[0]>=cut else []
