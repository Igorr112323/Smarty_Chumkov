"""Second pass: require corroboration for weak evidence and preserve sound boundaries."""
from .cause_choose import decode,score,disjoint,trap,coords,span,overlap

def rescue(g,cut,cfg,trace=False):
    output,history=decode(g,cut,cfg.get('start',{}),True)
    def save(n):
        if trace:
            history.append((n,list(output)))
    def emit(z):
        w=float(min(1.,.45*z['local']+.55*z['prob']))
        return span(*z['lr'],w)
    n=g['n']
    items=g['items']
    if g['direct'] is not None or not items:
        return (output,history) if trace else output
    def evidence(z):
        return .32*z['rescored']+.20*z['duel']+.18*z['contrast']+.12*z['unsup']+.18*z['align']
    def trust(z):
        # Require a new source of information beyond a re-estimated risk.
        if z['fraction']>=.50:
            return g['omission']>.29 and g['active']>.40 or z['unsup']>.85 and z['prob']>.40
        return z['contrast']>.17 and z['unsup']>.75 and z['align']>=.5
    if cfg.get('weak2'):
        method=cfg['weak2']
        weak=[z for z in items if z['stage']=='weak' and z['content']>=2]
        if method=='broad':
            weak=[z for z in weak if z['fraction']>=.5 and z['weakprob']>.12 and
                  z['risk']>.11 and g['broad']>.20 and g['omission']>.16]
        elif method=='island':
            weak=[z for z in weak if z['fraction']<.5 and trust(z) and z['weakprob']>.035
                  and z['duel']>.45 and z['risk']>.055]
        elif method=='overtake':
            weak=[z for z in weak if z['duel']>.65 and z['rescored']>.25 and trust(z)]
        elif method=='context':
            weak=[z for z in weak if z['risk']>.05 and z['local']>.46 and
                  z['weakprob']>.06 and z['contrast']>.25 and g['active']>.34]
        if weak:
            z=max(weak,key=evidence)
            if not output or (method=='overtake' and len(output)==1 and z['contrast']>.25):
                output=[emit(z)]
    save('weak2')
    if cfg.get('gate2') and g['base'] and not output:
        primary=g['base']
        odds=max((z['prob'] for z in items if any(overlap(z['lr'],coords(s))>=.50 for s in primary)),default=0.)
        model=.25*odds+.25*g['correct']+.22*g['active']+.18*g['omission']+.10*g['gl']
        near=g['q']>=cut-.25
        mode=cfg['gate2']
        if ((mode=='ensemble' and model>.375 and near) or
            (mode=='grounded' and near and g['gl']>.8 and g['avg']>.6 and odds>.20) or
            (mode=='weak_answer' and near and g['omission']>.25 and odds>.25)):
            output=list(primary)
    save('gate2')
    if cfg.get('multi2') and output:
        options=[z for z in items if z['fraction']<.50 and z['content']>=2 and z['stage'] in ('weak','eligible')
                 and z['unsup']>.70 and z['align']>.50 and z['risk']>.08 and z['local']>.38]
        secondary=sorted(options,key=evidence,reverse=True)
        if cfg['multi2']=='split' and len(output)==1 and coords(output[0])==(0,n-1):
            proposed=[]
            for z in secondary:
                if disjoint(z['lr'],proposed):
                    proposed.append(emit(z))
            if len(proposed)==2 and g['local']>g['broad'] and g['avg']<.75:
                output=proposed
        elif cfg['multi2']=='append':
            for z in secondary:
                if len(output)<2 and z['prob']>.14 and z['contrast']>.25 and disjoint(z['lr'],output):
                    output.append(emit(z))
    save('multi2')
    if cfg.get('filter2') and not output:
        # A refusal may be wrong if the text contains the topic AND a specific answer signal.
        opts=[]
        for z in items:
            if z['stage']!='filter' or z['content']<2:
                continue
            if z['reason']=='refusal_only':
                if g['traps'][15]>.55 and (g['traps'][9]>0 or g['omission']>.34) and g['gl']>.63:
                    opts.append(z)
            elif cfg['filter2']=='relations' and z['reason'] in ('supported_numbers','logical_support','content_aligned'):
                if z['contrast']>.25 and z['unsup']>.85 and z['prob']>.13:
                    opts.append(z)
        if opts:
            output=[emit(max(opts,key=evidence))]
    save('filter2')
    if cfg.get('snap2') and output:
        mode=cfg['snap2']
        if mode=='narrow' and len(output)==1 and coords(output[0])==(0,n-1):
            narrow=[z for z in items if z['fraction']<.5 and z['align']>.6 and
                    z['stage'] in ('weak','eligible') and z['contrast']>.28 and z['unsup']>.83 and
                    z['local']>.42 and g['broad']<.45]
            if narrow:
                output=[emit(max(narrow,key=evidence))]
        elif mode=='extend' and len(output)==1:
            lr=coords(output[0])
            if (lr[1]+1-lr[0])<.5*n and g['omission']>.27 and g['broad']>g['local'] and g['spread']<.52:
                output=[span(0,n-1,max(g['omission'],g['broad']))]
        elif mode=='align':
            for j,w in enumerate(output):
                lr=coords(w)
                best,u,b,h=max((overlap(lr,(b,h)),u,b,h) for b,h,u in g['units'])
                if (lr[1]+1-lr[0])<.6*n and best>.55 and u>.55 and disjoint((b,h),output[:j]+output[j+1:]):
                    output[j]=span(b,h,w['risk'])
    save('snap2')
    if cfg.get('partial2') and not output:
        danger=g['traps']
        method=cfg['partial2']
        admit=((method=='theme' and g['omission']>.24 and g['active']>.35 and g['broad']>.10) or
               (method=='anaphora' and danger[0] and danger[19]>.3) or
               (method=='fields' and trap(g) and g['omission']>.18 and g['active']>.36))
        if admit:
            output=[span(0,n-1,g['omission'])]
    save('partial2')
    return (output,history) if trace else output
