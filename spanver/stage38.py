"""A two-level risk decision using independent cues and paired contrasts.

The model consumes only evidence computed within one document and answer.
Missing evidence is separated from direct contradiction. Repetition of a
claim never acts as an independent source confirming that claim.
"""
from __future__ import annotations
import numpy as np
from .grounds38 import within
from .statement38 import bounded,local,gates
from .mixed38 import decode,routes as ordinary
from .fusion38 import values as contextual

def field(x,prefix,suffix):
    return x['hypothesis-'+prefix+'-'+suffix]

def model(m,z):
    x,u=z
    i=m['I']
    n=np.bincount(i)
    maximum=lambda v:within(v,i)
    mean=lambda v:within(v,i,'mean')
    minimum=lambda v:within(v,i,'min')
    f=contextual(m,z)
    a=gates(m,z)
    hand=ordinary(m,z)
    risk=bounded(.42*a['attested']+.25*a['concrete']+.33*a['half'])
    guard=u['guard']
    entail=u['semantic']
    detail=u['detail_mass']
    surface=u['grounding']
    novelty=bounded(.30*u['disc_ungrounded']+.24*detail+.22*u['asserted']+.24*(1.-surface))
    joint=bounded(.25*entail+.38*guard+.23*novelty+.14*u['contradiction'])
    conflict=bounded(np.maximum.reduce([u['contradiction'],u['slot_gap'],u['slot_conflict']*.80,
        u['disc_new_force']*.62,u['subjective']*.80,u['contrary']*.72]))
    vote=bounded(.29*joint+.28*f['generic']+.20*local(u,'relative')+.23*u['asserted_fact'])
    # Strong support may veto a doubtful proposal only with corroboration.
    votes=(guard<.18).astype(int)+(entail<.18).astype(int)+((surface>.78)&(detail<.18)).astype(int)
    veto=(votes>=2)&(conflict<.31)&(u['disc_new_force']<.56)
    quoted=(u['short_query']>.5)|(u['unchanged']>.5)|(u['disc_nonassertion']>.74)
    valid=(1.-.96*quoted)*(.40+.60*u['content_claim'])*(.68+.32*u['grant'])
    content=bounded(1.05*valid*(1.-.92*veto))
    support=bounded((1.-joint)*(.34+.66*surface)*valid)
    consensus=(.56*guard+.44*entail)*(1.-.6*(guard-entail)**2)
    shared=(.47*vote+.30*joint+.23*consensus)
    # Conditional heads mix matched, within-response training contrasts
    # with external examples. The independent branch has marginal targets.
    any_main=field(x,'mix','any')
    any_shift=field(x,'local','any')
    whole_main=field(x,'mix','whole')
    part_main=field(x,'mix','local')
    mixed=field(x,'local','local')
    scope=.62*field(x,'local','whole')+.38*field(x,'local','share')
    is_local=.55*mixed+.35*(1.-scope)+.10*field(x,'local','many')
    base=.46*field(u,'mix','hit')+.28*field(u,'mix','cover')+.26*field(u,'mix','overlap')
    shift=.35*field(u,'local','hit')+.24*field(u,'local','cover')+.41*field(u,'local','local')
    target=bounded((.44*shift+.28*base+.28*shared)*content)
    fact=bounded(.34*novelty+.29*joint+.19*conflict+.18*u['asserted_shift'])
    relative=target-mean(target)[i]
    local_change=shared-mean(shared)[i]
    shortfall=novelty-mean(novelty)[i]
    surprise=bounded(.32*relative+.4*local_change+.28*shortfall)
    impact=bounded(.5*fact+.3*conflict+.2*u['modifier'])
    emphasis=bounded(np.maximum(.62*impact+.38*joint,shared*.91))
    primary=bounded(.48*target+.52*shared*content)
    maximum_support=maximum(support)
    gap=maximum(primary)-minimum(primary)
    above=maximum(primary)-mean(primary)
    ranked=bounded(primary+.29*relative+.18*shortfall+.12*local_change)
    proof=bounded(.60*primary+.22*target+.18*emphasis*content)
    residual=bounded(.54*proof+.28*ranked+.18*target)
    alarm=bounded(.48*residual+.22*emphasis*content+.30*joint*content+.14*surprise)
    explicit=bounded(.21*shared+.44*fact+.35*joint)
    repeated=maximum(residual)
    # Account for dependence among units. A long response gets no bonus
    # just because many sentence comparisons were attempted.
    spend=.025*np.log2(n)
    peak=bounded(.60*repeated+.18*maximum(alarm)+.22*maximum(proof)-spend)
    source=.63*any_main+.37*any_shift
    teacher=.64*risk+.36*peak
    joint_risk=bounded(.45*source+.31*peak+.24*risk)
    allclear=minimum((veto|quoted).astype(float))
    penalty=1.-.76*allclear
    explicit_risk=maximum(explicit*content)-spend
    broad=bounded(.47*source+.18*mean(proof)+.21*teacher+.14*whole_main)
    especially=bounded(.32*any_main+.14*any_shift+.31*explicit_risk+.23*risk)
    # New facts in short, otherwise supported answers can be diluted by
    # sentence-level entailment. Rescue details and sharp discontinuities.
    detail_risk=maximum((.54*novelty+.2*u['contrary']+.16*u['slot_gap']+.10*u['disc_introduced_view'])*valid)
    recall=bounded(.40*joint_risk+.23*detail_risk+.22*maximum(impact*valid)+.15*any_main)
    head=bounded(.42*joint_risk+.28*source+.30*broad)
    recovery=bounded(np.maximum(head,.88*recall+.18*detail_risk))
    leap=bounded(.37*head+.22*recall+.24*source+.17*detail_risk)
    p=bounded(.5*joint_risk+.5*teacher)
    gate={
       'joint':joint_risk*penalty,'head':head*penalty,'robust':broad*penalty,
       'recovery':recovery*penalty,'detail':especially*penalty,
       'agreement':p*penalty,'short':np.where(n<=2,leap,p)*penalty,
       'adapt':np.where(n<=2,recovery,.55*joint_risk+.45*broad)*penalty,
       'soft':bounded(.6*source+.4*teacher),'two':bounded(.45*peak+.25*source+.30*teacher)*penalty,
       'strict':bounded(.5*broad+.5*source)*penalty,
    }
    trigger=bounded(.53*head+.47*peak)
    adjust=.14*(trigger[i]-.42)
    loose=np.maximum(.42,maximum(proof)[i]-.16)
    proximity=bounded(1.+1.25*np.minimum(0.,proof-loose))
    local_scores={
       'contrast':ranked,'fused':primary,'evidence':proof,'occurrence':target,'alarm':alarm,
       'residual':residual,'corroborated':bounded(.56*residual+.44*alarm+adjust)*content,
       'relative':bounded(.50*proof+.25*target+.25*ranked+adjust)*proximity,
       'claims':bounded(.36*residual+.33*joint*content+.31*proof+adjust)*proximity,
       'rare':bounded(.58*proof+.42*alarm+.095*conflict*content),
       'clean':bounded(.56*residual+.44*alarm)*proximity,
       'independent':bounded(.32*alarm+.33*explicit*content+.35*target+.13*surprise),
       'sparse':bounded(.49*residual+.51*primary+adjust)*proximity**2}
    active=(m['B'][:,1]-m['B'][:,0]>=24)&(valid>.32)
    number=np.bincount(i,weights=active.astype(float))
    continuous=(x['whole_list']<.33)
    prose=(number>=2)&continuous
    extended=(number>=3)&continuous
    long=(number>=4)&continuous
    credible=maximum_support>=.41
    anchors=maximum_support>=.55
    contrast=(gap>.21)&(above>.081)
    unique=(above>.15)|(maximum(surprise)>.15)
    favorable=(is_local>.417)|(part_main>.66*whole_main)
    changed=(maximum(u['subjective'])>.35)|(maximum(u['disc_introduced_view']*joint)>.58)
    reason=(favorable|changed|unique)
    supported=(anchors|credible&contrast)
    routes={'flat':n>0,'unified':n<0,'independent':hand['independent'],'distinct':hand['distinct'],
         'extended':hand['extended'],'prose':hand['prose'],'context':prose&credible,
         'passage':prose&supported&(reason|extended),'claims':extended|(prose&credible&unique),
         'shift':prose&(reason|supported),'sparse':prose&((anchors&contrast)|(credible&reason&extended)),
         'local':prose&((credible&reason)|long),'certain':prose&anchors&reason,
         'variable':(number>=2)&supported&(reason|extended),'plural':extended&(reason|credible),
         'majority':prose&(favorable|changed|credible)&(unique|long),'uniform':prose&credible&contrast,
         'trigger':prose&(long|changed|supported&unique),'agreement':prose&credible&(contrast|extended)}
    return gate,local_scores,routes,dict(contrast=contrast,exclusive=anchors&unique,prose=prose,local=favorable,
                hazard=alarm,proof=proof,relative=residual,old=f['individual'],support=support,gap=gap)

def boundaries(m,z):
    info=model(m,z)[3]
    cuts=np.r_[0,np.cumsum(np.bincount(m['I']))]
    result={key:[]for key in ('whole','change','local','certain')}
    for j,(l,r)in enumerate(zip(cuts,cuts[1:])):
        whole=[tuple(map(int,m['F'][j]))]
        result['whole'].append(whole)
        level=info['hazard'][l:r]
        high=level.max()
        primary=l+int(np.argmax(level))
        best=[tuple(map(int,m['B'][primary]))]
        credible=high>.40 and info['exclusive'][j]
        concentrated=credible and info['local'][j] and info['gap'][j]>.24
        result['change'].append(best if credible else whole)
        result['certain'].append(best if concentrated else whole)
        if credible and info['prose'][j]:
            pick=np.flatnonzero(level>=max(.43,high-.087))+l
            result['local'].append([tuple(map(int,m['B'][k]))for k in pick]or best)
        else:result['local'].append(whole)
    return result

def gate_map(m,z):return model(m,z)[0]
def unit_map(m,z):return model(m,z)[1]
def routes(m,z):return model(m,z)[2]

def infer(m,z,policy,confidence=False):
    gate,units,switches,detail=model(m,z)
    p,c=policy['response'],policy['units']
    a=gate[p['gate']]
    q=units[c['score']]
    boxes=decode(m,q,c['threshold'])
    full=boundaries(m,z)[p['shape']]
    take=switches[policy['switch']]
    result=[boxes[j]if take[j]else full[j]if a[j]>=p['threshold']else []for j in range(len(take))]
    if not confidence:return result
    assert len(result)==1
    if take[0]:
        scores={tuple(map(int,b)):float(v)for b,v in zip(m['B'],q)}
        return [(l,h,scores[l,h]) for l,h in result[0]]
    return [(l,h,float(a[0]))for l,h in result[0]]

def classify(m,z,policy):return infer(m,z,policy,True)
