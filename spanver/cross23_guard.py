"""Concordant abstention. Keep uncertain positives unless independent signals are weak."""
import math,re
from statistics import median
from .cross23_align import DENIAL,TRANS
from .cross23_cost import profile
from .claim_policy import overlap

def build(a,p,post,cond,word,gate):
    z=profile(a,p,post,cond,word,gate)
    if z['force'] or not z['selected']:return z
    r=z['ratings'];e=z['edges']
    g,f,tokens,lr=word
    pr,tr,rank=cond
    prob=r['presence'];x=e['original'];n=len(a)
    gap=r['basic'];density=r['density']
    d=DENIAL.search(a);rest=TRANS.search(a,d.end()) if d else None
    pure=float(d is not None and rest is None and a.count('.')<2)
    refusal=float(d is not None)
    uncertain=float(not p['safe'])
    drift=float(p['votes']<.50)
    margin=.75*density+.25*gap
    short=max(0.,min(1.,(270-n)/160))
    m1=.5*g[0]+.5*(1-f[0])
    m2=.5*pr[0]+.5*(1-tr[0])
    m3=(p['local']['positive']+p['sty'][0])*.5
    weak=sum(u<.36 for u in [m1,m2,m3])
    verified=float(min(m1,m2,m3)>.38)
    posterior=prob+.25*(r['token']-.35)
    trust=.52*r['broad']+.28*r['token']+.20*p['sty'][1]
    # Trim uncertain responses only in directions consistent with a localized subclaim.
    small=[(tuple(t),v) for t,v in rank if .12*n<=t[1]+1-t[0]<.50*n]
    if small:
        def merit(t):
            y,(q,j)=t
            return .65*q+.20*j+.10*overlap(y,p['short'][0])+.05*overlap(y,p['local']['region'])
        fav=max(small,key=merit)[0]
    else:fav=x
    compact=e['half']
    def protect(q):
        return x if overlap(x,fav)>=.5>overlap(q,fav) else q
    words=[(m.start(),m.end()-1) for m in re.finditer(r'\S+',a)]
    variants=[compact,x]
    for u,v in words:
        if u<x[0] or 2*(x[1]+1-u)<n:continue
        stop=next((h for _,h in words if 2*(h+1-u)>=n),n)
        if stop<=x[1]:variants.append((u,stop))
    def val(t):
        h=overlap(t,fav)
        return .4*overlap(t,compact)+.3*h+.3*(h>=.5)-.2*(t[1]-t[0])/n
    prefer=max(variants,key=val)
    line=prefer if trust<.44 else x
    keep=protect(e['hard'])
    dense=protect(e['middle'])
    edges=dict(original=x,protect=keep,flex=line,anchor=dense,
        front=protect(compact) if not p['safe'] or trust<.32 else x,
        secure=keep if weak>=1 else dense,
        natural=keep if pure or gap<.18 else dense,
        short=prefer if gap<.15 or trust<.38 else x,
        soft=protect(e['balance']),hard=e['hard'],middle=e['middle'],
        expand=x if r['token']>.42 and weak==0 else keep,
        compact=protect(compact) if trust<.425 else x,
        sparse=prefer if trust<.40 else x)
    avg=(m1+m2+m3)/3
    confidence=median([m1,m2,m3])
    rates=dict(density=margin,decline=gap-.1*refusal,
       joint=margin-.12*refusal,plain=margin-.2*pure,
       long=margin-.16*short,typical=margin-.08*short-.12*pure,
       rescue=margin+.10*verified-.10*pure,minimum=min(margin+.15,prob),
       dissenter=max(margin,prob-.24),agreement=margin-.035*weak,
       agree=margin-.045*weak-.10*refusal,stable=margin+.25*(avg-.4)-.1*refusal,
       votes=margin+.15*(p['votes']-.5),credible=margin+.15*(r['token']-.35)-.15*pure,
       backup=margin+.07*uncertain-.10*refusal,adverse=margin-.1*uncertain-.05*refusal,
       robust=median([margin,gap-.12*refusal,confidence-.18]),
       double=median([margin,gap-.12*refusal,posterior-.16]),
       triple=median([margin-.10*pure,prob-.2,confidence-.20]),
       flexible=margin-.12*refusal+.1*max(0.,confidence-.3)-.07*drift,
       active=margin+.06*(1.-drift)-.04*weak-.05*short,
       context=margin+.1*(m1-m2)-.12*refusal,novel=margin+.2*(m1-m3)-.10*pure)
    return dict(force=None,selected=True,edges=edges,ratings=rates)
