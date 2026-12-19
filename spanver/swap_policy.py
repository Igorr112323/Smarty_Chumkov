"""Study 21. Scores for all candidates, including the two original operating points."""
from .prec_policy import score,bounds
from .claim_policy import overlap

def table(z,p,post,post1,cut):
    x=score(z,p['long'])
    y=score(z,p['tydi'])
    cells=[]
    for r,w,u,v in zip(x,y,post,post1,strict=True):
        lin,tree,pure,whole=u
        chance=.52*lin+.48*tree
        old=.5*(r['quality']+r['rank'])+.08*r['agree']
        cost=(1.-pure)*min(2.,(r['h']-r['l']+1)/210)**.65
        value=.4*chance+.25*pure+.35*old+.06*r['agree']-.26*cost-.10*z['refusal']
        broad=w['quality']+.08*w['agree']+.055*(w['votes']-2)
        dense=.52*v[0]+.48*v[1]
        cells.append(dict(r,lr=(r['l'],r['h']),value=value,margin=value-cut,
                     other=broad-.32,other_votes=w['votes'],prior=chance,alt=dense,pure=pure,
                     whole=whole,cost=cost,width=r['h']-r['l']+1))
    if not cells:
        return cells
    best=max(cells,key=lambda r:r['value'])
    if z['base']:
        old=max(cells,key=lambda r:r['agree'])
        if best['value']<=old['value']+.045:
            best=old
    for r in cells:
        r['anchor']=r is best
        # Promote only the incumbent's rank. It still has to clear its unmodified cutoff.
        r['rank0']=r['margin']+1e-12
        if r is best:
            r['rank0']=max(t['margin'] for t in cells)+1e-10
        if z['refusal']:
            r['other']=-1.
    return cells

def active(cells):
    return next((c for c in cells if c['anchor']),None)

def endpoint(z,cells,mode):
    if z['direct'] is not None:
        return [bounds(s) for s in z['base']]
    if not cells:
        return []
    r=active(cells) if mode==0 else max(cells,key=lambda t:t['other'])
    return [r['lr']] if (r['margin'] if mode==0 else r['other'])>=0 else []

def details(z,cells):
    """Local evidence, scope and margins for alternative ways of selecting a unit."""
    for r in cells:
        loc=.4*r['loc']+.30*r['align']+.30*r['hit']
        risk=.30*r['prior']+.16*r['alt']+.16*r['pure']+.18*r['quality']+.20*r['rank']
        gap=r['hit']-z['avg']
        r['signals']=int(r['other_votes']>=2)+int(max(r['prior'],r['alt'])>=.45 and r['pure']>=.35)+int(
              (r['hit']>=.55 and r['align']>=.45) or (r['loc']>=.36 and gap>=.08))
        r['evidence']=risk+.04*r['signals']+.13*max(0,gap)-.07*r['cost']
        r['local']=.44*risk+.35*loc+.21*r['semantic']+.13*max(0,gap)
        r['global']=.55*risk+.25*r['whole']+.20*z['broad']
        r['agreement']=min(r['prior'],r['alt'])+.12*r['signals']
    return cells

def options(z,cells,base):
    """Precompute positions. All proposed boundaries are from the frozen grid."""
    top=active(cells)
    if not top or z['direct'] is not None:
        return {}
    edge=top['lr']
    shorter=[r for r in cells if r['width']<.92*top['width'] and
             r['l']>=top['l'] and r['h']<=top['h'] and r['align']>=.45]
    wider=[r for r in cells if r['width']>top['width'] and r['l']<=top['l'] and r['h']>=top['h']]
    alt=[r for r in cells if r!=top and overlap(r['lr'],edge)<.50]
    pairs=[r for r in cells if r['width']<.72*top['width'] and
           top['l']<=r['l']<=r['h']<=top['h'] and r['align']>=.55]
    def win(seq,name):
        return max(seq,key=lambda q:q[name],default=None)
    opts=dict(trim=win(shorter,'local'),join=win(wider,'evidence'),replace=win(alt,'evidence'),
              reverse=win(cells,'other'),support=win(cells,'agreement'),restore=win(cells,'evidence'))
    one=win(pairs,'local')
    two=win([r for r in pairs if one and not overlap(one['lr'],r['lr'])],'local')
    opts['split']=(one,two)
    return opts

def rotate(z,cells,base,opts,cfg):
    mode=cfg['mode'];t=cfg['t'];q=cfg['votes']
    if not opts:
        return base
    r=active(cells)
    if mode in ('trim','join','replace','split'):
        if not base:
            return base
        if mode=='split':
            a,b=opts['split']
            if not b or min(a['signals'],b['signals'])<q or min(a['local'],b['local'])-r['global']<t:
                return base
            return sorted([a['lr'],b['lr']])
        other=opts[mode]
        if not other or other['signals']<q:
            return base
        if mode=='trim':
            adv=other['local']-r['global']
        elif mode=='join':
            adv=other['evidence']-r['evidence']+.07*other['align']
        else:
            adv=other['evidence']-r['evidence']
        return [other['lr']] if adv>=t else base
    if mode=='discard':
        if base and r['signals']<q and r['margin']<t:
            return []
        return base
    if mode=='swap' and base and r['signals']<q and r['margin']<=cfg['drop']:
        return []
    if base:
        return base
    other=opts.get(mode,r)
    if not other or other['signals']<q or other['margin'] < -t:
        return []
    if mode=='reverse' and other['other']<0:
        return []
    if mode=='support' and min(other['alt'],other['prior'])<.32:
        return []
    return [other['lr']]
