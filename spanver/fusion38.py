"""Combine frozen evidence with local and global regressions.

Risk of an error and evidence for marking a long interval are estimated
separately. Context corrections never involve another answer.
"""
from __future__ import annotations
import numpy as np
from .grounds38 import within
from .mixed38 import routes as choices,gate_map as standard,boundaries as spans,decode
from .jury38 import unit_map as manual
from .statement38 import bounded

def values(m,z):
    x,u=z
    i=m['I']
    def avg(v):return within(v,i,'mean')
    def high(v):return within(v,i)
    base=manual(m,z)
    flip=bounded(u['semantic']*.30+u['guard']*.33+u['contradiction']*.10+u['slot_gap']*.12+u['detail_mass']*.15)
    vote=.34*base['combined']+.22*base['context']+.19*base['confident']+.25*base['judgment']
    support=(1.-u['unchanged'])*(1.-.8*u['disc_nonassertion'])*(1.-u['short_query'])*(.6+.4*u['grant'])
    local=.45*u['hypothesis-mix-hit']+.33*u['hypothesis-mix-cover']+.22*u['hypothesis-mix-overlap']
    isolated=.50*u['hypothesis-mix-local']+.25*u['hypothesis-mix-hit']+.25*u['hypothesis-mix-cover']
    combined=bounded(.45*vote+.39*local*support+.16*flip*support)
    opinion=bounded(.47*u['modifier']+.27*u['disc_introduced_view']+.26*u['disc_asserted_mass'])
    specific=bounded(.37*vote+.21*flip*support+.23*isolated*support+.19*opinion*support)
    good_evidence=(1.-.39*u['semantic']-.33*u['guard']-.28*u['detail_mass'])*u['content_claim']
    strong=high(good_evidence)
    internal=combined-avg(combined)[i]
    outlier=bounded(combined+.45*internal)
    focal=bounded((.52*combined+.48*specific)+.28*internal)
    supervised=bounded((1.24*local*.7+.30*vote)*support)
    broad=x['hypothesis-mix-whole']
    any_risk=x['hypothesis-mix-any']
    whole=.53*broad+.47*x['hypothesis-mix-share']
    additions=x['hypothesis-mix-local']+.25*x['hypothesis-mix-many']
    individual=bounded(.51*outlier+.19*support*flip+.30*supervised)
    gap=high(combined)-within(combined,i,'min')
    return dict(generic=vote,specific=specific,combined=combined,strong=strong,flip=flip,whole=whole,any=any_risk,
        supplemental=additions,local=local*support,individual=individual,outlier=outlier,focal=focal,supervised=supervised,
        gap=gap,opinion=opinion,isolated=isolated*support)

def gate_map(m,z):
    i=m['I']
    a=values(m,z)
    x,u=z
    old=standard(m,z)
    prior=old['soft']
    response=bounded(.78*a['any']+.22*a['whole'])
    score=a['combined']
    averages=within(score,i,'mean')
    high=within(score,i)
    claim=within(a['individual'],i)
    units=np.bincount(i)
    # Discount a maximum of many noisy comparisons rather than assigning
    # a higher prior probability of error to every long answer.
    peak=bounded(.68*claim+.32*high-.028*np.log2(units))
    joint=.53*response+.30*peak+.17*prior
    agree=bounded(np.sqrt(np.maximum(0,response*prior)))
    consensus=.40*peak+.25*averages+.35*agree
    support=.46*old['strict']+.22*old['concrete']+.32*response
    return dict(own=response,global_mean=.46*averages+.54*response,agreement=agree,hybrid=consensus,
        peak=peak,combined=joint,anchored=support,ordinary=prior,
        guarded=bounded(.41*support+.22*averages+.37*peak),uniform=.6*prior+.40*joint)

def unit_map(m,z):
    x,u=z
    i=m['I']
    f=values(m,z)
    q=manual(m,z)
    response=bounded(.70*f['any']+.30*f['supplemental'])
    release=.4*f['flip']+.6*f['opinion']
    adjustment=.14*(response[i]-.4)
    return dict(outlier=f['outlier'],focal=f['focal'],individual=f['individual'],local=f['local'],supervised=f['supervised'],
        combined=f['combined'],specific=f['specific'],language=f['generic'],entailment=q['hybrid'],
        linked=bounded(f['combined']+adjustment),
        paired=bounded(f['focal']+.10*(f['strong'][i]-.38)+adjustment),
        corroborated=bounded(.4*f['combined']+.35*f['specific']+.25*release*(u['content_claim']>.20)),
        confirmed=bounded(.5*f['local']+.50*f['generic']))

def routes(m,z):
    a=values(m,z)
    x,u=z
    i=m['I']
    n=np.bincount(i)
    pre=choices(m,z)
    long=np.bincount(i,weights=(m['B'][:,1]-m['B'][:,0]>=38))>=2
    list_form=x['whole_list']>=.33
    regular=~list_form&long
    unrelated=a['supplemental']>.67*a['whole']
    strong=a['strong']>.50
    contrast=a['gap']>.21
    ambiguous=a['whole']<.38
    local_effect=within(a['isolated'],i)>.21
    return dict(flat=n>0,unified=n<0,distinct=pre['distinct'],prose=pre['prose'],extended=pre['extended'],
        independent=pre['independent'],marked=pre['marked'],evidence=regular&strong,isolated=regular&unrelated,
        conditional=regular&(unrelated|local_effect|contrast),long=regular,coherent=regular&strong&contrast,
        predicted=(n>1)&unrelated&(ambiguous|contrast),plural=regular&((n>=4)|strong|unrelated),
        conservative=regular&(n>=3)&(contrast|strong)&(ambiguous|local_effect),salient=regular&contrast)

def boundaries(m,z):
    result=spans(m,z)
    f=values(m,z)
    i=m['I']
    values_u=f['individual']
    cuts=np.r_[0,np.cumsum(np.bincount(i))]
    for key,strict in [('nucleus',False),('dominant',True)]:
        boxes=[]
        for j,(l,r)in enumerate(zip(cuts,cuts[1:])):
            k=l+int(np.argmax(values_u[l:r]))
            single=(values_u[k]>.37 and f['gap'][j]>.20 and f['strong'][j]>.44)
            if strict:single=single and f['supplemental'][j]>.8*f['whole'][j]
            boxes.append([tuple(map(int,m['B'][k]))]if single else result['broad'][j])
        result[key]=boxes
    return result

def infer(m,z,policy):
    a,b=policy['response'],policy['units']
    left=gate_map(m,z)[a['gate']]
    shape=boundaries(m,z)[a['shape']]
    right=decode(m,unit_map(m,z)[b['score']],b['threshold'])
    return [right[j]if pick else shape[j]if left[j]>=a['threshold']else []for j,pick in enumerate(routes(m,z)[policy['switch']])]

def classify(m,z,policy):
    boxes=infer(m,z,policy)[0]
    if routes(m,z)[policy['switch']][0]:
        score=unit_map(m,z)[policy['units']['score']]
        support={tuple(map(int,pos)):float(r)for pos,r in zip(m['B'],score)}
        return [(l,r,support[l,r])for l,r in boxes]
    value=float(gate_map(m,z)[policy['response']['gate']][0])
    return [(l,r,value)for l,r in boxes]
