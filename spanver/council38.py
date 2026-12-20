"""Calibrated local evidence under a change of topic.

Use log-odds as well as probabilities, so two saturated outputs still
express differing strengths of evidence within a long response. A content
claim must be checked against its document before any style cue contributes.
"""
from __future__ import annotations
import numpy as np
from .grounds38 import within
from .statement38 import bounded,gates
from .mixed38 import decode,routes as legacy
from .fusion38 import values as evidence

def temper(p,t):
    p=np.clip(p,1.e-6,1.-1.e-6)
    return 1./(1.+np.exp((np.log1p(-p)-np.log(p))/t))

def score(m,z):
    x,u=z
    i=m['I'];n=np.bincount(i)
    avg=lambda v:within(v,i,'mean')
    hi=lambda v:within(v,i)
    low=lambda v:within(v,i,'min')
    spread=lambda v:hi(v)-low(v)
    def joint(key,target):
        return target['hypothesis-local-'+key]
    f=evidence(m,z)
    base=gates(m,z);old=legacy(m,z)
    g=u['guard'];e=u['semantic']
    a,b=temper(g,2.25),temper(e,1.87)
    under=bounded(.36*a+.28*b+.21*np.sqrt(a*b)+.15*np.minimum(a,b))
    # Two independent neural scores plus exact and approximate overlap.
    lex=bounded(.28*u['grounding']+.23*u['fact_chain']+.24*(1.-u['detail_mass'])+.25*u['disc_support'])
    confirm=((g<.21).astype(int)+(e<.21).astype(int)+((lex>.70)&(u['slot_missing']<.2)).astype(int))
    novelty=bounded(.29*u['detail_mass']+.19*u['disc_uninterrupted']+.19*u['disc_ungrounded']+
        .13*u['disc_novel_predicate']+.10*u['disc_new_modifier_count']+.10*(1.-lex))
    strong=bounded(.50*u['contradiction']+.20*u['slot_conflict']+.18*u['disc_escalation']+.12*u['slot_risk'])
    copied=((confirm>=2)&(strong<.28)&(u['slot_missing']<.32))|(u['unchanged']>.5)
    other=(1.-u['disc_nonassertion'])*(1.-u['short_query'])*(.55+.45*u['grant'])*(.68+.32*u['content_claim'])
    weight=other*(1.-.92*copied)
    support=bounded((1.-.58*a-.42*b)*(.57+.43*lex)*other)
    extreme=np.maximum.reduce([u['contrary'],u['slot_gap'],strong,.72*u['disc_new_force']])
    # Marker *introduction*, not its mere appearance in a sentence.
    attitude=np.maximum.reduce([u['modifier'],u['disc_introduced_view'],u['disc_attribution_gap'],
        u['disc_unsupported_inference'],u['lift_total'],u['lift_reported']*.74])
    insert=bounded(.18*u['disc_new_topic']+.20*u['disc_changed_frame']+.16*u['disc_contrast']+
        .24*u['disc_introduced_example']+.22*u['disc_novel_inside'])
    opinion=bounded(.42*attitude+.23*insert+.22*novelty+.13*u['disc_ungrounded'])*under
    novelty_peak=bounded(.55*novelty+.30*insert+.15*u['independent'])
    quality=.39*under+.30*novelty+.18*extreme+.13*opinion
    suspicion=bounded(.39*quality+.34*under+.27*np.maximum(extreme,opinion))
    main=.47*u['hypothesis-mix-hit']+.29*u['hypothesis-mix-cover']+.24*u['hypothesis-mix-overlap']
    local=.47*joint('hit',u)+.30*joint('cover',u)+.23*joint('overlap',u)
    learned=bounded(.42*main+.58*local)
    consensus=bounded(.38*under+.28*quality+.20*learned+.14*f['generic'])
    calibration=bounded(.36*learned+.29*quality+.35*under)
    semantic=bounded((.43*under+.27*novelty+.30*learned)*weight)
    balanced=bounded((.35*consensus+.30*calibration+.21*f['generic']+.14*suspicion)*weight)
    accurate=bounded((.53*under+.21*novelty+.26*learned+.07*extreme)*weight)
    adjacent=bounded(.4*novelty_peak+.38*suspicion+.22*local)
    under_ratio=under-avg(under)[i]
    difference=balanced-avg(balanced)[i]
    # A comparison with the other units excludes dilution by the length
    # of the current assertion. No request outside this document is used.
    margin=difference*n[i]/np.maximum(n[i]-1,1)
    gap=novelty-avg(novelty)[i]
    unique=bounded(.45*margin+.30*gap+.25*under_ratio)
    elevated=bounded(.7*balanced+.30*accurate+.30*unique)
    probable=bounded((.42*consensus+.30*suspicion+.28*adjacent)*weight+.12*unique)
    relative=bounded(.66*balanced+.34*semantic+.21*margin+.13*gap)
    human=bounded((.31*under+.23*quality+.26*learned+.20*opinion+.095*extreme)*weight+.18*unique)
    compatible=bounded(.45*elevated+.30*human+.25*probable)
    confidence=bounded(.41*semantic+.38*learned*weight+.21*balanced)
    similar=bounded(.56*confidence+.44*compatible)
    penalty=np.maximum(0.,hi(similar)[i]-similar-.16)
    prior=.64*x['hypothesis-mix-any']+.36*joint('any',x)
    agreement=.40*base['strict']+.32*base['attested']+.28*base['concrete']
    y=.51*hi(balanced)+.49*hi(accurate)
    broad_score=bounded(.46*prior+.32*agreement+.22*avg(balanced))
    peak=bounded(.6*y+.40*prior-.035*np.log2(n))
    q=bounded(.41*prior+.28*agreement+.15*y+.16*avg(confidence))
    fact=bounded(.45*prior+.28*hi(weight*quality)+.27*hi(weight*novelty))
    supplement=hi(weight*bounded(.4*novelty+.38*extreme+.22*opinion))
    body=bounded(.43*peak+.32*q+.25*fact)
    zero=(1.-.83*low((copied|(other<.12)).astype(float)))
    trigger=bounded(.36*body+.38*q+.26*peak)
    amount=.12*(trigger[i]-.44)
    short=bounded(.37*fact+.22*agreement+.22*prior+.19*supplement)
    global_scores={
        'guard':trigger*zero,'peak':peak*zero,'average':q*zero,
        'subtle':np.where(n<3,short,q)*zero,
        'mix':(.52*broad_score+.48*peak)*zero,
        'dual':(.46*agreement+.54*body)*zero,
        'factual':(.44*fact+.56*body)*zero,
        'learned':(.61*prior+.39*trigger)*zero,
        'broad':broad_score*zero,'open':(.48*prior+.52*agreement)}
    local_scores={
        'semantic':semantic,'emphasis':elevated,'explicit':human,'opinion':probable,
        'agreement':balanced,'relative':relative,'confidence':confidence,
        'changes':compatible,'absolute':accurate,'matched':similar,
        'together':bounded(compatible+amount-.5*penalty),
        'minimal':bounded(similar+amount-.8*penalty),
        'isolated':bounded(.57*accurate+.43*human+amount-.42*penalty)}
    countable=(m['B'][:,1]-m['B'][:,0]>=29)&(other>.42)
    active=np.bincount(i,weights=countable)
    listfree=x['whole_list']<.34
    plain=listfree&(active>=2)
    rich=listfree&(active>=3)
    many=listfree&(active>=4)
    anchored=hi(support)>.39
    well=hi(support)>.52
    focused=(spread(balanced)>.20)&(hi(balanced)-avg(balanced)>.075)
    coherent=(hi(unique)>.10)|(hi(opinion)>.51)|(hi(extreme*under)>.61)
    authored=(hi(attitude*under)>.41)|(hi(insert*under)>.42)
    routed=plain&anchored
    routes={
        'flat':n>0,'unified':n<0,'distinct':old['distinct'],'prose':old['prose'],
        'extended':old['extended'],'independent':old['independent'],
        'evidence':routed,'context':plain&well,'facts':plain&focused,
        'selective':routed&(well|focused|coherent),'shift':plain&(anchored|coherent),
        'local':rich|(routed&focused),'assertions':rich&(anchored|focused|coherent),
        'long':many|(routed&coherent),'claims':plain&(many|anchored|authored),
        'style':plain&(anchored|authored)&(rich|coherent),'sensitive':plain,
        'majority':(active>=2)&(rich|anchored&focused),'claimonly':rich,
        'language':plain&(authored|focused&anchored)}
    return global_scores,local_scores,routes,dict(well=well,focused=focused,routed=routed,semantic=semantic,
        balanced=balanced,opinion=opinion,relative=relative,support=support,similar=similar,extreme=extreme)

def boundaries(m,z):
    f=score(m,z)[3]
    cuts=np.r_[0,np.cumsum(np.bincount(m['I']))]
    options={k:[]for k in ('whole','best','strong')}
    for j,(l,r)in enumerate(zip(cuts,cuts[1:])):
        full=[tuple(map(int,m['F'][j]))]
        highest=float(np.max(f['similar'][l:r]))
        strongest=l+int(np.argmax(f['similar'][l:r]))
        one=[tuple(map(int,m['B'][strongest]))]
        thin=f['well'][j]and f['focused'][j]and highest>.49
        clear=thin and f['routed'][j]and (f['opinion'][strongest]>.35 or f['extreme'][strongest]>.43)
        options['whole'].append(full)
        options['best'].append(one if thin else full)
        options['strong'].append(one if clear else full)
    return options

def gate_map(m,z):return score(m,z)[0]
def unit_map(m,z):return score(m,z)[1]
def routes(m,z):return score(m,z)[2]
def infer(m,z,policy,confidence=False):
    gate,unit,route,_=score(m,z)
    a,b=policy['response'],policy['units']
    x=gate[a['gate']]
    y=unit[b['score']]
    boxes=decode(m,y,b['threshold'])
    broad=boundaries(m,z)[a['shape']]
    split=route[policy['switch']]
    output=[boxes[j]if split[j]else broad[j]if x[j]>=a['threshold']else []for j in range(len(split))]
    if not confidence:return output
    assert len(output)==1
    if split[0]:
        lookup={tuple(map(int,k)):float(s)for k,s in zip(m['B'],y)}
        return [(l,h,lookup[l,h])for l,h in output[0]]
    return [(l,h,float(x[0]))for l,h in output[0]]

def classify(m,z,policy):return infer(m,z,policy,True)
