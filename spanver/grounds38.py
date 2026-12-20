"""Claim-level support in original coordinates. All branches see only the given texts."""
import math
import numpy as np


def saturate(x):
    return np.minimum(1.,np.maximum(0.,x))


def describe(mat,local):
    values=mat['U'if local else'X']
    fields=mat['unit_names' if local else 'names']
    v={k:values[:,i].astype(np.float64)for i,k in enumerate(fields)}
    c=v['top_contra']
    e=v['top_ent']
    p=v['top_neutral']
    equiv=v['g_longest_match']
    copy=v['g_ordered']
    exact=v['text_in_doc']
    coverage=v['g_content']
    soft=v['g_soft']
    matched=v['l_soft']
    support=.36*soft+.27*coverage+.20*copy+.17*v['l_ordered']
    conf=saturate((c-.18)*1.45)*(.65+.35*matched)
    semantic=1.-e
    neutral=1.-e-.35*c
    novelty=(1.-support)
    novelty2=saturate(.32*(1.-soft)+.26*(1.-matched)+.20*(1.-copy)+.22*np.minimum(1.,v['g_weak_gap']/4.))
    novel=1.-np.exp(-v['g_miss']*.19)
    gap=1.-np.exp(-v['g_gap_char']/24.)
    phrase=saturate(.30*(1.-equiv)+.30*v['g_gap_share']+.4*novelty2)
    anchored=saturate(matched*1.45)
    num=(v['g_num_miss']>0)*anchored
    name=saturate(.5*v['g_introduced_names'])
    modal=np.maximum.reduce([v['diff_neg'],v['diff_necessary'],v['diff_quant'],v['diff_possibility']])
    facts=np.maximum.reduce([num*.74,conf,saturate(name)*.62,modal*.65])
    assertion=np.maximum.reduce([v['r_certainty'],v['r_opinion'],v['r_necessary']])
    opinion=.5*v['r_opinion']+.23*v['r_uncertain']+.27*assertion
    nli=.54*(1.-e)+.20*c+.26*novelty2
    minority=.5*gap+.3*(1.-e)+.2*phrase
    entity=.8*novelty2+.2*facts
    transfer=.34*(1.-e)+.16*c+.19*novelty2+.12*gap+.11*facts+.08*opinion
    # A quoted question and a statement about missing information are weak
    # evidence for an incorrect factual assertion. Do not veto the whole answer.
    refused=v['r_abstain']*(1.-v['r_append']*.55)
    nonclaim=saturate(.78*refused+.56*v['qmark']+.30*(v['terms']<=1))
    sure=np.maximum(.90*exact,.6*(copy>=.99)*(v['terms']>=4)*(1.-c))
    scale=(1.-nonclaim*.91)*(1.-sure)
    grounded=np.maximum(transfer,.70*conf+.22*facts)*scale
    return dict(semantic=semantic,contradiction=c,gap=gap,novelty=novelty2,quantity=facts,
        neutral=neutral,phrase=phrase,opinion=opinion,entity=entity,nli=nli,minority=minority,
        transfer=transfer,grounded=grounded,scope=saturate(transfer*.54+facts*.46)*scale,
        absent=nonclaim,scale=scale,entailed=e)


def scores(mat,models=None):
    features=[describe(mat,b)for b in (False,True)]
    for name,(x,u) in (models or {}).items():
        for channel,z in zip(features,(x,u)):
            for j,c in enumerate(('p','box','cover','multi','local')):
                channel[name+'_'+c]=z[:,j]
        features[0][name]=.48*x[:,0]+.29*x[:,1]+.23*x[:,2]
        features[1][name]=.48*u[:,0]+.29*u[:,1]+.23*u[:,2]
    return features


def within(values,I,mode='max'):
    n=int(I[-1])+1
    if mode=='max':
        r=np.full(n,-np.inf)
        np.maximum.at(r,I,values)
    elif mode=='min':
        r=np.full(n,np.inf)
        np.minimum.at(r,I,values)
    elif mode=='mean':
        r=np.bincount(I,weights=values)/np.bincount(I)
    else:
        raise ValueError(mode)
    return r


def pick(mat,channels,kind,method):
    pair,unit=channels
    x=pair[kind]
    u=unit[kind]
    I=mat['I']
    cnt=np.bincount(I)
    peak=within(u,I)
    low=within(u,I,'min')
    mu=within(u,I,'mean')
    first=np.r_[0,np.cumsum(cnt)[:-1]]
    if method=='whole':return x,mat['F']
    if method=='local':return u,mat['B']
    if method=='delta':return saturate(.91*u+.24*(u-low[I])-.04*np.log(cnt[I])),mat['B']
    if method=='blend':return .78*u+.22*x[I],mat['B']
    if method=='gain':
        return saturate(u*.75+.25*(u-mu[I]+.43)+.12*(x[I]-mu[I])),mat['B']
    if method=='max':
        idx=np.array([lo+np.argmax(u[lo:lo+size])for lo,size in zip(first,cnt)])
        return peak,mat['B'][idx]
    if method=='auto':
        idx=np.array([lo+np.argmax(u[lo:lo+size])for lo,size in zip(first,cnt)])
        single=peak>mu+.16
        return .50*peak+.50*x,np.where(single[:,None],mat['B'][idx],mat['F'])
    raise ValueError(method)


def activate(mat,channels,kind,method,cut):
    s,boxes=pick(mat,channels,kind,method)
    assoc=mat['I'] if method in ('local','delta','blend','gain')else np.arange(len(s))
    out=[[]for _ in mat['F']]
    for i,b in zip(assoc[s>=cut],boxes[s>=cut]):
        out[i].append(tuple(map(int,b)))
    return out
