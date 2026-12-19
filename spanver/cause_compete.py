"""Compare the estimated chance of a correct local and broad selection before applying a C budget."""
from .cause_rank import coords,overlap,span
from .cause_choose import disjoint

def compete(g,mode):
    if g['direct'] is not None:
        return [(s,1.) for s in g['direct']]
    items=g['items']
    if not items:
        return []
    q=g['q']
    primary=g['base']
    n=g['n']
    broad=g['broad']
    omit=g['omission']
    active=g['active']
    local=g['local']
    global_e=g['gl']
    mean=g['avg']
    primary_is_wide=bool(primary and 2*(primary[0]['end']+1-primary[0]['start'])>=n)
    candidates=[]
    for z in items:
        if z['content']<2:
            continue
        if z['stage']=='filter' and not (z['reason']=='refusal_only' and g['traps'][15]>.6 and omit>.24):
            continue
        if z['stage']=='support' and (omit<.24 or z['fraction']<.5):
            continue
        chosen=max((overlap(z['lr'],coords(s)) for s in primary),default=0.)
        if z['fraction']>=.5:
            chance=.29*z['prob']+.23*broad+.22*omit+.09*mean+.10*global_e+.07*active
            merit=.72*chance+.19*chosen*q+.09*z['fraction']
            strength=.58*chance+.22*z['risk']+.20*active
        else:
            chance=.21*z['prob']+.12*z['weakprob']+.14*z['duel']+.15*z['unsup']+.19*z['contrast']+.10*z['align']+.09*local
            merit=.91*chance+.09*q*chosen
            strength=.42*chance+.21*z['risk']+.18*local+.19*active
            if z['stage']=='weak' and z['contrast']<.20:
                strength*=.80
        candidates.append((z,merit,strength))
    wide=[item for item in candidates if item[0]['fraction']>=.5]
    small=[item for item in candidates if item[0]['fraction']<.5]
    wide.sort(key=lambda u:-u[1])
    small.sort(key=lambda u:-u[1])
    def emit(choice,confidence):
        return [(span(*choice['lr'],min(1.,float(confidence))),float(confidence))]
    if mode in ('switch','recover','multi','joint'):
        retained=[(s,q) for s in primary]
        if primary:
            same=wide if primary_is_wide else small
            evidence=same[0][2] if same else g['correct']
            w=.70*q+.19*evidence+.11*g['correct']
            retained=[(s,w) for s in primary]
        if small:
            z,mass,p=small[0]
            # Local evidence must carry a sentence-level explanation.
            if (z['contrast']>.18 and z['align']>.40 and beats_wide(mass,wide)
                and (z['prob']>.13 or z['risk']>.18 or z['contrast']>.45)):
                retained=emit(z,.58*p+.42*max(mass,q))
        if not retained and mode!='switch' and wide:
            z,mass,p=wide[0]
            if (omit>=.18 and g['any']>.25) or (broad>.24 and z['prob']>.22):
                retained=emit(z,.60*p+.40*mass)
        if not primary and mode=='joint' and not retained and small:
            z,mass,p=small[0]
            if z['unsup']>.74 and z['prob']>.18:
                retained=emit(z,.5*p+.5*mass)
        if mode=='multi' and len(retained)==1:
            prior=retained[0][0]
            for z,mass,p in small:
                if z['contrast']>.15 and z['unsup']>.75 and disjoint(z['lr'],[prior]) and mass>.43:
                    return retained+emit(z,p)
        return retained
    if not candidates:
        return []
    if mode=='posterior':
        z,mass,p=max(candidates,key=lambda it:it[1])
        return emit(z,.5*p+.5*mass)
    if mode=='relative':
        def benefit(item):
            z,mass,p=item
            return .48*mass+.35*p+.17*(omit if z['fraction']>=.5 else local)
        chosen=max(candidates,key=benefit)
        return emit(chosen[0],benefit(chosen))
    raise ValueError(mode)

def beats_wide(mass,wide):
    return not wide or mass>wide[0][1]-.015
