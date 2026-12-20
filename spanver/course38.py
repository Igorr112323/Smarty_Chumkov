"""Compare the scope of an unsupported assertion with support elsewhere.

Two decision paths are scored on unmodified answer intervals. The same
branching and veto logic is used in development and in the application.
"""
from __future__ import annotations
import numpy as np
from .grounds38 import within
from .statement38 import bounded,gates,local
from .mixed38 import decode,routes as simple
from .fusion38 import values as base

def evidence(m,z):
    x,u=z
    i=m['I']
    n=np.bincount(i)
    hi=lambda a:within(a,i)
    avg=lambda a:within(a,i,'mean')
    low=lambda a:within(a,i,'min')
    b=base(m,z)
    claim=u['content_claim']*(.56+.44*u['grant'])
    template=bounded(u['disc_nonassertion']+.94*u['unchanged']+.95*u['short_query'])
    redflag=bounded(np.maximum.reduce([u['slot_gap'],u['contradiction'],u['contrary']*.86,u['assumption']*.62]))
    transfer=bounded(.30*u['semantic']+.32*u['guard']+.17*u['detail_mass']+.09*u['asserted']+.12*redflag)
    # Triangulate support. No single NLI output suffices for a clean veto.
    semantic=(u['semantic']<.19).astype(int)
    verified=(u['guard']<.18).astype(int)
    copied=((u['grounding']>.76)&(u['detail_mass']<.16)).astype(int)
    clean=((semantic+verified+copied)>=2)&(redflag<.34)
    blank=((template>.85)&(redflag<.25))|clean
    content=(1.-template)*(.55+.45*claim)
    supportive=bounded(1.-transfer)*claim
    view=u['subjective']
    specific=bounded(.4*u['asserted_fact']+.23*u['asserted_shift']+.16*redflag+.12*u['assumption']+.09*u['novel_claim'])
    c=.33*transfer+.47*b['generic']+.20*specific
    relative=c+.40*(c-avg(c)[i])
    # All heads have conditional targets. In a mixed response prefer the
    # conditional unit contrast; for an isolated claim use ordinary risk.
    marginal=x['hypothesis-mix-any']
    broad=.54*x['hypothesis-mix-whole']+.46*x['hypothesis-mix-share']
    separate=bounded(.5*(1.-broad)+.40*x['hypothesis-mix-local']+.10*x['hypothesis-mix-many'])
    unit=.43*u['hypothesis-mix-hit']+.19*u['hypothesis-mix-dense']+.16*u['hypothesis-mix-cover']+.22*u['hypothesis-mix-overlap']
    rank=u['hypothesis-mix-local']
    defect=bounded(.38*unit+.26*rank+.36*c)
    place=bounded(.37*unit+.24*rank+.24*relative+.15*specific)
    adj=bounded(.5*place+.28*unit+.22*relative+.12*(marginal[i]-.4))
    subtle=bounded(.48*adj+.28*defect+.24*transfer+.09*view)
    score_1=bounded(transfer*.58+redflag*.22+specific*.20)
    score_2=bounded(.44*local(u,'relative')+.20*b['generic']+.36*defect)
    score_3=bounded(.27*b['specific']+.48*subtle+.25*score_1)
    veto=blank.astype(float)
    corroborated=bounded(.55*score_2+.45*score_3)*content*(1.-.85*veto)
    signal=bounded(.28*transfer+.46*defect+.26*specific)*content
    score={
        'conditional':defect*content,
        'contrast':place*content,
        'specific':adj*content,
        'linked':subtle*content,
        'direct':unit*content,
        'universal':score_1*content,
        'grounded':score_2*content,
        'broad':score_3*content,
        'veto':corroborated,
        'select':bounded(signal+.18*(signal-avg(signal)[i])+.07*redflag*content)*(1.-.83*veto),
        'rank':bounded((.50*rank+.30*transfer+.2*specific+.13*(marginal[i]-.4))*content)*(1.-.78*veto),
        'two':bounded((.60*corroborated+.40*score_1*content)+.12*(relative-c))
    }
    old=gates(m,z)
    risk=.26*old['strict']+.50*old['attested']+.24*old['concrete']
    pair=.49*marginal+.24*risk+.27*hi(signal)
    shift=.024*np.log2(n)
    peak=bounded(.47*hi(corroborated)+.34*hi(signal)+.19*hi(score_1*content)-shift)
    allclear=low(blank.astype(float))
    wide=bounded(.48*marginal+.22*broad+.16*avg(signal)+.14*risk)
    whole=bounded(.59*pair+.41*wide)
    direct=.72*marginal+.28*risk
    blind=.55*risk+.45*peak
    veto_response=(1.-.73*allclear)
    response={
        'candidate':pair,'risk':risk,'transfer':blind,'scope':wide,'combined':whole,
        'own':marginal,'linked':direct,'guarded':(.29*peak+.45*direct+.26*whole)*veto_response,
        'shared':(.34*avg(signal)+.27*peak+.39*marginal)*veto_response,
        'two':(.32*blind+.28*peak+.40*direct)*veto_response
    }
    meaningful=(m['B'][:,1]-m['B'][:,0]>=30)&(claim>.30)
    howmany=np.bincount(i,weights=meaningful.astype(float))
    free=howmany>=2
    gap=hi(corroborated)-low(corroborated)
    strong=hi(supportive)>.5
    various=(gap>.165)&strong
    residual=hi(transfer*content)-avg(transfer*content)
    related=(howmany>=3)&(x['whole_list']<.33)
    coarse=simple(m,z)
    separated=(separate>.445)|(residual>.225)|(hi(view)>.39)
    switches={
        'unified':n<0,'flat':n>0,
        'independent':coarse['independent'],'extended':coarse['extended'],
        'distinct':coarse['distinct'],'prose':coarse['prose'],
        'evidence':free&strong&(x['whole_list']<.33),
        'conditional':free&separated,
        'length':free&(related|various),
        'separate':(n>1)&(separate>.46)&(various|related),
        'plural':related&(separated|various|strong),
        'marked':free&(various|separated|related)&(x['whole_list']<.34),
        'clear':free&(various|((residual>.235)&separated)),
        'direct':free&strong&(separated|related|various),
        'point':free&(howmany>=3)&((x['whole_list']<.34)|various),
        'related':related&(separate>.39)&(various|(residual>.16))
    }
    return response,score,switches,dict(score=corroborated,gap=gap,free=free,clean=clean,
        strong=strong,split=separate,wide=broad,signal=signal,claim=claim,residual=residual)

def boundaries(m,z):
    info=evidence(m,z)[3]
    i=m['I']
    counts=np.bincount(i)
    cuts=np.r_[0,counts.cumsum()]
    broad=[[(int(l),int(r))] for l,r in m['F']]
    result={'wide':broad,'dominant':[],'relative':[],'contiguous':[]}
    for j,(l,r)in enumerate(zip(cuts,cuts[1:])):
        s=info['score'][l:r]
        peak=int(np.argmax(s))+l
        best=float(s.max())
        one=[tuple(map(int,m['B'][peak]))]
        regular=info['free'][j]and info['strong'][j]and best>.42
        gap=float(info['gap'][j])
        high=regular and gap>.29 and info['split'][j]>.34
        result['dominant'].append(one if high else broad[j])
        keep=[k for k in range(l,r)if info['score'][k]>=max(best-.10,.41)and not info['clean'][k]]
        single=regular and gap>.22 and keep and len(keep)<r-l
        result['relative'].append([tuple(map(int,m['B'][a]))for a in keep]if single else broad[j])
        if single and (info['wide'][j]<.63 or info['residual'][j]>.20):
            ranges=[]
            for k in keep:
                if ranges and ranges[-1][1]==k-1:ranges[-1]=(ranges[-1][0],k)
                else:ranges.append((k,k))
            result['contiguous'].append([(int(m['B'][a,0]),int(m['B'][b,1]))for a,b in ranges])
        else:result['contiguous'].append(broad[j])
    return result

def gate_map(m,z):return evidence(m,z)[0]
def unit_map(m,z):return evidence(m,z)[1]
def routes(m,z):return evidence(m,z)[2]

def infer(m,z,policy,with_confidence=False):
    response,score,switches,_=evidence(m,z)
    left,right=policy['response'],policy['units']
    a=response[left['gate']]
    u=score[right['score']]
    pick=switches[policy['switch']]
    boxes=boundaries(m,z)[left['shape']]
    claims=decode(m,u,right['threshold'])
    output=[claims[j]if option else (boxes[j]if a[j]>=left['threshold']else []) for j,option in enumerate(pick)]
    if not with_confidence:return output
    assert len(output)==1
    if pick[0]:
        lookup={tuple(map(int,b)):float(t)for b,t in zip(m['B'],u)}
        return [(l,r,lookup[l,r]) for l,r in output[0]]
    return [(l,r,float(a[0]))for l,r in output[0]]

def classify(m,z,policy):
    return infer(m,z,policy,True)
