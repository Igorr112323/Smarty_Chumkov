"""One-step marginal benefit at the desired F1. No feature depends on a reference."""
import numpy as np
from .cause_rank import coords,overlap,span
from .compact_claims import probability

def attributes(g):
    features=[]
    for z in g['items']:
        lr=z['lr']
        ref=max((overlap(lr,coords(s)) for s in g['base']),default=0.)
        coverage=z['fraction']
        risk=z['risk']
        competing=[w['risk'] for w in g['items'] if overlap(lr,w['lr'])<.5]
        nearby=[w['risk'] for w in g['items'] if overlap(lr,w['lr'])>=.5]
        strong=max(competing,default=0.)
        diff=risk-strong
        v=[ref,ref==1.,coverage*g['broad'],risk*g['any'],risk*g['local'],risk*z['unsup'],
           strong,diff,risk/(risk+strong+.01),len(nearby),max(nearby),
           sum(nearby)/len(nearby),risk-max(nearby),float(coverage>.5),
           z['align']*z['contrast'],z['unsup']-z['high'],int(z['stage']=='filter'),
           int(z['stage']=='weak'),int(z['stage']=='eligible')]
        features.append(z['x']+g['traps']+v)
    return features

def predict_gain(g,heads):
    vectors=attributes(g)
    if not vectors:
        return
    for z,x in zip(g['items'],vectors):
        z['gain']=sum(probability(x,h)[1] for h in heads)/len(heads)

def choose_gain(g,name):
    if g['direct'] is not None:
        return [(s,1.) for s in g['direct']]
    values=[]
    for z in g['items']:
        if z['content']<2:
            continue
        a=z['lr']
        wide=z['fraction']>=.50
        choice=max((overlap(a,coords(s)) for s in g['base']),default=0.)
        post=z['gain']
        if z['stage']=='filter' and not (post>.30 and z['unsup']>.55):
            continue
        # A proposed emission with probability p improves expected 2TP - .5*(P+G) at p>.25.
        # This assumes no collision. Subsequent proposals have to be disjoint.
        chance=.65*post+.35*z['prob']
        if name=='boost':
            chance=post
        if name in ('conserve','target'):
            chance=.62*post+.18*z['prob']+.20*g['q']*choice
        if name in ('target','union','multispan'):
            if wide:
                chance=.72*chance+.12*g['omission']+.16*g['broad']
            else:
                chance=.76*chance+.16*z['local']+.08*z['contrast']
        values.append((z,float(chance),choice))
    if not values:
        return []
    if name=='protect':
        # A replacement costs the expected hit on the original answer.
        primary=g['base']
        prev=max((p for z,p,w in values if w>=.5),default=0.)
        alt,p,_=max(values,key=lambda t:t[1])
        if primary and p<=prev+.12:
            return [(s,.62*g['q']+.38*prev) for s in primary]
    values.sort(key=lambda t:(-t[1],-t[2],t[0]['lr']))
    result=[]
    for z,p,w in values:
        if any(not(z['lr'][1]<s['start'] or z['lr'][0]>s['end']) for s,q in result):
            continue
        if result and (name!='multispan' or p<.25 or z['unsup']<.70):
            continue
        result.append((span(*z['lr'],p),p))
        if len(result)>=2 or name!='multispan':
            break
    return result
