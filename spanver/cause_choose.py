"""Score candidates and apply separately ablatable recovery rules."""
import numpy as np
from .cause_rank import coords,overlap,span

def prob(x,m):
    z=(np.asarray(x)-m['mu'])/m['sd']
    return 1./(1.+np.exp(-np.clip(z@np.asarray(m['w'])+m['b'],-30.,30.)))

def score(g,h):
    items=g['items']
    q=g['signals']
    t=g['traps']
    g['omission']=float(prob(t+q,h['omit']))
    g['active']=float(prob(t+q,h['active']))
    g['correct']=float(prob(q+t,h['correct']))
    if not items:
        return g
    x=np.asarray([z['x'] for z in items],dtype=float)
    leader={coords(s) for s in g['base']}
    ref=max(range(len(items)),key=lambda i:(tuple(items[i]['lr']) in leader,items[i]['risk']))
    generic=prob(x,h['candidate'])
    weak=prob(x,h['weak'])
    duel=prob(x-x[ref],h['contrast'])
    for j,z in enumerate(items):
        z['lr']=tuple(z['lr'])
        z['unit']=tuple(z['unit'])
        z['prob']=float(generic[j])
        z['duel']=float(duel[j])
        z['weakprob']=float(weak[j])
        # Independent weak-candidate evidence and a contrast against the accepted rival.
        weak_risk=.42*generic[j]+.29*weak[j]+.29*generic[j]**.5*duel[j]
        z['rescored']=float(weak_risk if z['stage']=='weak' else generic[j])
        bonus=.14*z['align']+.18*z['unsup']+.23*z['contrast']
        z['local']=min(1.,.33*z['rescored']+.12*z['duel']+bonus)
    return g

def disjoint(s,output):
    return all(s[1]<u['start'] or s[0]>u['end'] for u in output)

def trap(g):
    t=g['traps']
    # t[0] dangling reference, t[9] missing fields, t[10] list,
    # t[13] denial and t[15] topic visibly present despite the denial.
    return bool(t[0] or t[9] or t[10] or t[15]>.35 or t[24] or (t[2] and t[4]<.18))

def decode(g,cut,cfg,trace=False):
    a=g['a']
    n=len(a)
    items=g['items']
    primary=g['base']
    q=g['q']
    active=g['active']
    omit=g['omission']
    history=[]
    raw=primary if q>=cut else []
    if g['direct'] is not None:
        raw=g['direct']
    output=list(raw)
    def save(name):
        if trace:
            history.append((name,list(output)))
    def put(lr,w):
        return span(lr[0],lr[1],min(1.,max(0.,float(w))))
    save('initial')
    if g['direct'] is None and items:
        weak=[z for z in items if z['stage']=='weak' and z['content']>=2]
        if cfg.get('risk') and weak:
            mode=cfg['risk']
            def value(z):
                if mode=='head':
                    return z['rescored']
                if mode=='duel':
                    return .52*z['rescored']+.24*z['duel']+.24*z['unsup']
                if mode=='context':
                    return .66*z['local']+.17*active+.17*g['any']
                return .48*z['local']+.30*z['rescored']+.22*(omit if z['fraction']>=.5 else g['local'])
            z=max(weak,key=value)
            target={'head':.255,'duel':.46,'context':.41,'balanced':.33}[mode]
            if value(z)>=target and (not output or z['duel']>.65 and z['contrast']>.25):
                output=[put(z['lr'],value(z))]
        save('weak')
        if cfg.get('gate') and primary and not output and q<cut:
            mode=cfg['gate']
            corroborate=.40*g['correct']+.24*g['gl']+.22*g['avg']+.14*active
            strong=max((z['prob'] for z in items if any(overlap(z['lr'],coords(u))>=.5 for u in primary)),default=0.)
            if mode=='verify':
                admit=q>=cut-.20 and corroborate>=.43 and strong>=.20
            elif mode=='local':
                admit=q>=cut-.28 and (g['correct']>.38 or strong>.49) and max(g['gl'],g['avg'])>.65
            elif mode=='prior':
                admit=q>=cut-.24 and (.45*strong+.35*g['correct']+.20*omit)>.33
            else:
                admit=q+.30*min(1.,corroborate+strong)>=cut and active>.36 and g['correct']>.24
            if admit:
                output=list(primary)
        save('final_cut')
        if cfg.get('multi') and output:
            options=[z for z in items if z['stage']=='eligible' and z['content']>=2 and
                     z['fraction']<.6 and disjoint(z['lr'],output)]
            for z in sorted(options,key=lambda v:-v['local']):
                if len(output)>=2:
                    break
                if z['local']>=cfg['multi'] and z['align']>=.35 and z['unsup']>.50:
                    output.append(put(z['lr'],z['local']))
        save('rank')
        if cfg.get('filter') and not output:
            options=[]
            for z in items:
                if z['stage']!='filter' or z['content']<2:
                    continue
                denial=z['reason']=='refusal_only'
                if denial:
                    if g['traps'][15]>.30 and omit>.10:
                        options.append(z)
                elif cfg['filter']!='denial' and z['reason']!='too_short':
                    if z['unsup']>.74 and (omit>.23 or z['prob']>.26 or z['contrast']>.34):
                        options.append(z)
            if options:
                z=max(options,key=lambda z:z['rescored']+.18*z['fraction'])
                output=[put(z['lr'],.5*z['unsup']+.5*z['prob'])]
        save('filtered')
        if cfg.get('support') and not output:
            candidates=[z for z in items if z['stage']=='support' and z['content']>=2 and
                       z['fraction']>.50 and z['risk']>=z['cut']-.08]
            if candidates and (g['gl']>.68 or omit>.25):
                z=max(candidates,key=lambda v:v['prob'])
                output=[put(z['lr'],max(omit,z['prob']))]
        save('support')
        if cfg.get('undo') and len(output)==1 and coords(output[0])==(0,n-1):
            # Reverse a whole-answer expansion only with strong surviving local support.
            candidates=[z for z in items if z['stage']=='eligible' and z['fraction']<.5 and z['content']>=2]
            best=max(items,key=lambda z:z['risk']*(z['lr'][1]+1-z['lr'][0])**.1)
            if candidates and best['fraction']<.5:
                z=max(candidates,key=lambda v:v['local'])
                if z['local']>cfg['undo'] and z['align']>.4:
                    output=[put(z['lr'],z['local'])]
        save('widened')
        if cfg.get('bounds') and output:
            mode=cfg['bounds']
            altered=[]
            for j,w in enumerate(output):
                lr=coords(w)
                covered=(lr[1]-lr[0]+1)/n
                others=altered+output[j+1:]
                candidates=[z for z in items if z['content']>=2 and z['stage'] not in ('filter','support') and
                            disjoint(z['lr'],others) and overlap(lr,z['lr'])>.15]
                if mode=='snap' and covered<.55:
                    fit=max(((overlap(lr,(b,h)),u,b,h) for b,h,u in g['units']),default=(0,0,0,0))
                    if fit[0]>.43 and fit[1]>.64 and disjoint(fit[2:],others):
                        w=put(fit[2:],w['risk'])
                elif candidates and mode!='snap':
                    if mode=='contrast' and covered>.65 and g['spread']>.55 and g['broad']<.46:
                        opts=[z for z in candidates if z['fraction']<.66]
                        if opts:
                            z=max(opts,key=lambda t:t['local'])
                            if z['local']>.39 and z['contrast']>.16:
                                w=put(z['lr'],z['local'])
                    elif mode=='refit' and covered<.65:
                        z=max(candidates,key=lambda t:t['local']+.25*overlap(lr,t['lr']))
                        if z['local']>.43:
                            w=put(z['lr'],z['local'])
                altered.append(w)
            output=altered
            if mode=='join' and len(output)>1:
                ordered=sorted(output,key=coords)
                joined=[]
                for s in ordered:
                    if joined and not a[joined[-1]['end']+1:s['start']].strip(' ,;:—-\n\t'):
                        prev=joined.pop()
                        joined.append(put((prev['start'],s['end']),max(s['risk'],prev['risk'])))
                    else:
                        joined.append(s)
                output=joined
        save('bounds')
    if cfg.get('omit') and not output:
        mode=cfg['omit']
        exact=g['direct']==[]
        eligible=not exact or mode=='quote'
        if mode=='anchor':
            take=trap(g) and omit>.19
        elif mode=='quote':
            take=exact and trap(g) and omit>.25
        elif mode=='topic':
            take=omit>.30 and active>.38
        else:
            take=trap(g) and omit>.26 and (g['gl']>.48 or g['traps'][15]>.35)
        if take and eligible:
            output=[put((0,n-1),omit)]
    save('omission')
    return (output,history) if trace else output
