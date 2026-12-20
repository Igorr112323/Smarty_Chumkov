"""Universal support pooling: mean and corroborated outlier risk play distinct roles."""
from __future__ import annotations
import numpy as np
from .grounds38 import within
from .statement38 import bounded,local
from .mixed38 import gate_map as ordinary,unit_map as statements,routes as pathways,boundaries,decode

def gate_map(m,z):
    x,u=z
    i=m['I'];n=np.bincount(i)
    def avg(v):return within(v,i,'mean')
    def peak(v):return within(v,i)
    vote=statements(m,z)
    base=ordinary(m,z)
    balanced=.54*vote['relative']+.24*vote['fact']+.22*vote['agreement']
    mean=avg(balanced)
    first=peak(balanced)
    ordinary_risk=base['concrete']
    elevated=avg(vote['omitted'])
    strong=peak(vote['omitted'])
    # A missing named or quantitative fact can affect the entire conclusion,
    # even where the individual expression alone is too short to mark.
    slot=.55*x['slot_missing']+.45*avg(u['slot_missing'])
    support=avg(u['disc_introduced_example']*u['asserted'])
    weighted=bounded(.51*mean+.23*first+.26*ordinary_risk)
    role=bounded(.42*mean+.17*ordinary_risk+.23*first+.18*support)
    context=bounded(.33*elevated+.23*mean+.22*ordinary_risk+.22*first)
    signals=dict(mean=mean, weighted=weighted,role=role,context=context,
        quantity=.77*mean+.23*slot,concur=.61*weighted+.22*context+.17*slot,
        entities=.56*role+.28*weighted+.16*slot,alert=.32*weighted+.29*context+.21*first+.18*slot,
        prior=base['soft'])
    if 'learned-mix-blend' in x:
        corpus=x['learned-mix-source']
        learned=x['learned-mix-neutral']
        signals.update(learner=.46*corpus+.38*mean+.16*slot,global_vote=.40*learned+.46*context+.14*slot,
            consensus=.66*learned+.34*weighted,both=.5*learned+.5*ordinary_risk)
    return signals

def unit_map(m,z):
    u=z[1]
    i=m['I']
    confirm=.54*u['semantic']+.26*u['guard']+.20*u['novelty']
    unseen=.31*u['disc_contrast']+.24*u['disc_introduced_example']+.20*u['modifier']+.25*u['detail_mass']
    change=.67*confirm+.33*unseen
    support=(.35+.65*u['grant'])*(.26+.74*u['content_claim'])*(1.-u['short_query'])
    topic=.35*u['semantic']+.29*u['guard']+.16*u['novelty']+.10*u['contrary']+.10*u['disc_contrast']
    score=.46*topic+.31*u['hybrid']+.23*change
    consensus=bounded((u['semantic']-.35)/.60)*bounded((u['guard']-.40)/.55)
    new=bounded(.64*unseen+.26*u['slot_risk']+.24*u['disc_new_force']+.10*u['contradiction'])
    proof=bounded(.27*consensus+.27*score+.20*u['asserted']+.26*new)
    agreement=bounded(.40*u['guard']+.21*u['semantic']+.12*u['slot_risk']+.16*u['detail_mass']+.11*u['modifier'])
    uncertainty=within(score,i,'mean')
    residual=bounded(score+.25*(score-uncertainty[i]))
    signals=dict(hybrid=u['hybrid']*(u['content_claim']>.2),entail=confirm*support,
        factual=topic*support,contrast=change*support,combined=score*support,confident=proof*support,
        consensus=agreement*support,context=residual*support,
        strict=bounded(.68*proof+.21*topic+.11*unseen)*support,
        judgment=bounded(.43*score+.27*u['hybrid']+.14*u['modifier']+.16*u['disc_ungrounded'])*support)
    if 'external-mix-own' in u:
        sensitive=u['external-mix-joined']
        direct=u['external-mix-own']
        signals.update(readout=.45*direct+.55*score*support,layered=.55*sensitive+.45*proof*support,
            mixture=.40*direct+.30*u['hybrid']+.30*agreement*support,learned=direct)
    return signals

def routes(m,z):
    x,u=z
    i=m['I']
    base=pathways(m,z)
    count=np.bincount(i)
    support=.55*u['semantic']+.45*u['guard']
    top=within(support,i)
    low=within(support,i,'min')
    relative=within(u['disc_contrast'],i)
    gap=within(u['disc_ungrounded'],i)
    assertion=within(u['subjective'],i)
    independent=np.bincount(i,weights=(u['declarative']>0.)*(u['answer_list']==0))
    clear=(independent>=2)&(x['whole_list']<.34)
    enough=(independent>=3)&(x['whole_list']<.34)
    salient=(assertion>=.30)|(relative>=.34)|(gap>=.67)
    explicit=(top>.70)&(top-low>.36)
    detached=(independent>=4)&(x['whole_list']==0.)
    return dict(prose=base['prose'],extended=base['extended'],independent=base['independent'],
        distinct=base['distinct'],flat=base['flat'],unified=base['unified'],marked=base['marked'],
        plain=detached,phrase=clear&salient,coherent=clear&explicit,
        expression=clear&salient&explicit,partial=clear&((relative>=.27)|(assertion>=.38))&(top>.65),
        novel=base['marked']|detached,selective=base['marked']|(enough&explicit),
        objective=enough&salient&explicit,explain=(base['marked']&explicit)|detached)

def infer(m,z,policy):
    left=policy['response']
    right=policy['units']
    route=routes(m,z)[policy['switch']]
    gate=gate_map(m,z)[left['gate']]
    shape=boundaries(m,z)[left['shape']]
    y=unit_map(m,z)[right['score']]
    boxes=decode(m,y,right['threshold'])
    return [b if t else p if v>=left['threshold'] else []for b,t,p,v in zip(boxes,route,shape,gate)]

def classify(m,z,policy):
    assert len(m['F'])==1
    if routes(m,z)[policy['switch']][0]:
        right=policy['units']
        values=unit_map(m,z)[right['score']]
        return [(int(l),int(h),float(t))for (l,h),t in zip(m['B'],values)if t>=right['threshold']]
    left=policy['response']
    gate=gate_map(m,z)[left['gate']][0]
    boxes=boundaries(m,z)[left['shape']][0] if gate>=left['threshold']else []
    return [(l,h,float(gate))for l,h in boxes]
