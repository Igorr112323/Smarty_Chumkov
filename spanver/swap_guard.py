"""A replacement must justify its extent independently of the score margin."""
import re
from .swap_policy import active,overlap

def decorate(a,cells):
    # Use the same whitespace tokens as the historical metric.
    units=[(m.start(),m.end()-1) for m in re.finditer(r'\S+',a)]
    for r in cells:
        r['words']=sum(any(r['l']<=x<=r['h'] for x in token) for token in units)
        r['bill']=r['words']*(1.-r['pure'])
        r['elected']=.5*(r['prior']+r['alt'])+.20*r['signals']+.15*r['align']
    return cells

def select(cells,opts,base,cfg):
    if not opts:
        return base
    mode=cfg['mode']
    incumbent=active(cells)
    target=opts['replace']
    if not base:
        if mode not in ('one_in','near_saved'):
            return []
        if incumbent['margin']>=-cfg['gap'] and incumbent['signals']>=cfg['need'] and (
            incumbent['words']<=cfg['length'] and (mode=='one_in' or incumbent['other']>=0)):
            return [incumbent['lr']]
        return []
    if mode in ('one_in','drop','near_saved') and incumbent['margin']<cfg['drop'] and incumbent['signals']<2:
        return []
    if mode in ('subset','shortlist','substitute'):
        v=[r for r in cells if overlap(r['lr'],incumbent['lr'])<.5 and
             r['words']<=incumbent['words'] and r['signals']>=2]
        if mode=='subset':
            v=[r for r in v if r['l']>=incumbent['l'] and r['h']<=incumbent['h']]
        target=max(v,key=lambda r:r['elected'] if mode=='substitute' else r['evidence'],default=None)
    if not target or target['signals']<2:
        return base
    if mode=='expected':
        if target['bill']>incumbent['bill'] or target['words']>incumbent['words']*1.25:
            return base
    elif target['words']>incumbent['words']:
        return base
    if mode=='two_views' and (target['alt']<incumbent['alt'] or target['prior']<incumbent['prior']):
        return base
    if target['evidence']-incumbent['evidence']<cfg['edge']:
        return base
    return [target['lr']]
