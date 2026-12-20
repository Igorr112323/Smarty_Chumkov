"""Distinguish attributable claims, opinions and broad unsupported answers."""
from __future__ import annotations
import numpy as np
from .grounds38 import within

def signals(a,d,src,mat,z):
    from .meaning38 import features,augment
    cols,values=features(a,d,src)
    extras=augment(mat,z,cols,values[:1],values[1:])
    for ch,e in zip(z,extras):
        e['raw_nli']=e.pop('nli')
        for k in set(ch)&set(e):
            if not np.array_equal(ch[k],e[k]):raise ValueError('channel collision')
        ch.update(e)
    return z

def bounded(x):
    return np.clip(x,0.,1.)

def local(z,mode):
    g=z['guard']
    e=z['semantic']
    h=z['hybrid']
    raw=z['asserted_fact']
    t=z['subjective']
    a=z['asserted']
    c=z['content_claim']*(.38+.62*z['grant'])
    q=z['contrary']
    n=z['novel_claim']
    absent=z['disc_nonassertion']
    score=bounded((.23*z['lift_reported']+.23*z['lift_adjective']+.16*z['lift_added']+
        .18*z['disc_introduced_view']+.2*z['disc_new_force'])*g*e*1.52)
    if mode=='raw':
        y=h
    elif mode=='assertion':
        y=c*(.60*h+.28*raw+.12*score+.095*n+.10*q)
    elif mode=='agree':
        y=c*(.19*h+.12*raw+.36*z['agree']+.20*a+.13*z['detail_mass']+.10*q+.12*score)
    elif mode=='specific':
        y=c*(.26*z['agree']+.28*raw+.24*a+.16*z['disc_ungrounded']+.06*z['slot_gap']+.14*score+.11*q)
    elif mode=='relative':
        y=c*(.34*h+.17*z['agree']+.18*raw+.18*a+.12*z['disc_contrast']+.10*q+
         .11*score+.11*z['above_detail_mass']+.07*z['above_guard'])
    elif mode=='language':
        y=c*(.52*raw+.19*z['asserted_shift']+.15*z['agree']+.12*z['disc_uninterrupted']+
           .09*z['link_gap']+.15*score+.06*q)
    elif mode=='counter':
        severe=np.maximum(score,np.maximum(bounded(.84*z['slot_risk']+.20*q)*g,z['contradiction']*g))
        y=c*(.36*h+.25*raw+.17*a+.10*g+.09*e+.18*severe)
    elif mode.startswith('external-'):
        y=z[mode]
    else:raise ValueError(mode)
    return bounded(y)*(1.-.75*absent)

def gates(mat,z):
    x,u=z
    i=mat['I']
    n=np.bincount(i)
    peak=lambda v:within(v,i)
    mean=lambda v:within(v,i,'mean')
    h=x['hybrid']
    p=peak(u['hybrid'])
    y=local(u,'assertion')
    highest=peak(y)
    cred=(1.-u['disc_nonassertion'])*(.44+.56*u['grant'])
    mix=peak((.44*u['guard']+.18*u['semantic']+.22*u['novelty']+.16*u['quantity'])*cred)
    reason=peak((.64*u['asserted_fact']+.18*u['asserted_shift']+.18*u['detail_mass'])*cred)
    categorical=peak((u['assumption']*.48+u['slot_gap']*.34+.18*u['link_gap'])*cred)
    multiple=np.log2(n)
    trust=peak(.62*u['guard']+.38*u['semantic'])
    a=.5*(h+p)
    broad=.54*h+.35*p+.11*x['guard']-.036*multiple
    supported=.34*h+.25*highest+.24*mix+.17*reason-.028*multiple
    miss=peak((.4*u['disc_introduced_example']+.25*u['disc_uninterrupted']+.35*u['novelty'])*cred)
    linguistic=.26*a+.30*supported+.20*reason+.13*miss+.11*categorical
    contrast=highest-mean(y)
    selective=.34*highest+.22*reason+.21*mix+.16*a+.07*x['guard']+.055*contrast-.04*multiple
    # A grounded refusal can contain a separate and unsupported follow-up.
    followup=peak(u['disc_after_refusal']*u['content_claim']*u['asserted']*u['guard'])
    pair=.48*x['guard']+.32*x['semantic']+.20*x['asserted']
    jointly=.40*a+.26*reason+.24*pair+.10*highest-.038*multiple
    guard=.43*mix+.22*reason+.25*highest+.10*peak(u['asserted_shift'])-.04*multiple
    detailed=np.maximum(.46*broad+.54*guard,.82*highest-.025*multiple)
    value=.36*x['guard']+.30*x['asserted_fact']+.34*h
    witness=.44*p+.26*highest+.16*mix+.14*peak(u['guard']*u['grant'])
    guided=.52*value+.48*witness-.035*multiple+.11*followup
    out=dict(half=a,strict=broad,conjunction=jointly,attested=supported,concrete=selective,style=linguistic,
        dual=detailed,grounded=guard,remedy=guided)
    for k in x:
        if k.startswith('learned-'):out[k]=x[k]
    return {k:bounded(v)for k,v in out.items()}

def parts(mat,z):
    x,u=z
    i=mat['I']
    n=np.bincount(i)
    ix=np.r_[0,np.cumsum(n)]
    full=[tuple(map(int,b))for b in mat['F']]
    units=[tuple(map(int,b))for b in mat['B']]
    pure=u['content_claim']*(1.-u['answer_list'])
    trusted=(1.-.59*u['guard']-.41*u['semantic'])*u['content_claim']
    identity=x['whole_list']
    distinct=u['independent']*(.7+.3*u['declarative'])*pure
    independent=np.bincount(i,weights=(distinct>=.38)*1.)
    flags=dict(clear=(independent>=2)&(identity<=.34),several=(independent>=3)&(identity<=.34),
        thick=(independent>=4)&(identity<.34),any=(n>1),none=(n<0),
        passages=(independent>=2)&(identity<.34)&(within(trusted,i)>.28))
    return ix,full,units,flags,trusted

def select(block,y,policy):
    # Every emitted interval corresponds to contiguous, non-overlapping original units.
    cuts,full,boxes,flags,support=block
    group=policy['group']
    independent=flags.get(group,flags['none'])
    floor=policy['floor']
    slack=policy['slack']
    fallback=policy.get('fallback','soft')
    out=[]
    for j,(l,r)in enumerate(zip(cuts,cuts[1:])):
        if r-l==1 or group=='whole':
            out.append([full[j]])
            continue
        q=y[l:r]
        top=int(np.argmax(q))
        peak=q[top]
        index=int(l+top)
        if independent[j]:
            t=min(peak,max(floor,peak-slack))
            if fallback=='abstain'and peak<floor:
                out.append([])
                continue
            indices=[a for a in range(l,r)if y[a]>=t]
            if fallback=='cohesive'and len(indices)>1 and q.min()>.44 and support[l:r].max()<.32:
                out.append([full[j]])
            else:out.append([boxes[a] for a in indices])
            continue
        if fallback=='default':
            out.append([full[j]])
            continue
        evidence=support[l:r]
        chosen=[a for a in range(l,r)if y[a]>=max(.46,peak-.105)]
        if not chosen:chosen=[index]
        strong=max([support[a]for a in range(l,r)if a not in chosen]or[0.])
        if (strong>=(.86 if fallback=='narrow'else .70) and peak-q.min()>.25):
            segments=[]
            for k in chosen:
                if segments and segments[-1][1]==k-1:segments[-1]=(segments[-1][0],k)
                else:segments.append((k,k))
            out.append([(boxes[a][0],boxes[b][1])for a,b in segments])
        else:out.append([full[j]])
    return out

def run(mat,z,cfg):
    block=parts(mat,z)
    y=local(z[1],cfg['mode'])
    b=select(block,y,cfg['shape'])
    g=gates(mat,z)[cfg['gate']]
    return g,[t if score>=cfg['threshold']else []for t,score in zip(b,g)]
