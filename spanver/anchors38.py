"""Selective sentence localization based on independent evidence of supported neighbours."""
import numpy as np
from .grounds38 import within

def stack(features,signals):
    p,u=signals
    owner=features['I']
    size=np.bincount(owner)
    first=np.r_[0,np.cumsum(size)]
    trusted=(1.-.6*u['guard']-.4*u['semantic'])*(1.-u['absent'])
    weak=.72*u['guard']+.28*u['semantic']
    warranted=(1.-u['semantic'])*(1.-u['guard'])
    return owner,size,first,trusted,weak,warranted


def risk(m,z,series,gate):
    owner,size,first,trusted,weak,warranted=series
    x,u=z
    peak=within(u['hybrid'],owner)
    high=within(u['guard'],owner)
    h=x['hybrid']
    a=x['guard']
    if gate=='document':t=h
    elif gate=='half':t=.5*(h+peak)
    elif gate=='strict':t=.55*h+.45*peak-.035*np.log2(size)
    elif gate=='corroborated':t=.40*h+.26*peak+.17*a+.17*high-.04*np.log2(size)
    elif gate=='union':t=np.maximum(.76*h+.24*a,.94*peak-.025*np.log2(size))
    elif gate=='verify':t=.55*x['verify']+.45*within(u['verify'],owner)
    elif gate=='linguistic':
        t=.35*h+.31*peak+.20*x['edit_p']+.14*x['origin_p']-.04*np.log2(size)
    else:raise ValueError(gate)
    return np.clip(t,0.,1.)


def stage(m,z,series,heuristic):
    owner,size,first,trusted,weak,warranted=series
    x,u=z
    h=u['hybrid']
    if heuristic=='hybrid':
        q=h
    elif heuristic=='evidence':
        q=(.55*h+.24*u['verify']+.21*u['guard'])
    elif heuristic=='sensitive':
        q=(.58*h+.18*u['verify']+.24*u['semantic'])*(.68+.32*u['scale'])
    elif heuristic=='facts':
        q=np.maximum(.68*h+.32*u['verify'],u['scale']*(.48*u['quantity']+.28*weak))
    else:raise ValueError(heuristic)
    return q


def decode(m,z,series,local,*,anchor,margin,style,minimum):
    owner,size,first,trusted,weak,warranted=series
    x,u=z
    spans=[]
    b=m['B']
    for i,(left,right)in enumerate(zip(first,first[1:])):
        text=[tuple(map(int,m['F'][i]))]
        if right-left==1:
            spans.append(text)
            continue
        q=local[left:right]
        proof=trusted[left:right]
        best=int(np.argmax(q))
        peak=q[best]
        strength=proof.max()
        # Require that a supported passage covers part of the response
        # *outside* the strongest doubtful unit before narrowing the result.
        threshold=min(max(minimum,peak-margin),peak)
        indexes=[j for j in range(left,right) if local[j]>=threshold]
        proof_rest=max([trusted[j] for j in range(left,right)if j not in indexes]or[0.])
        contrast=peak-q.min()
        localize=(proof_rest>=anchor and contrast>=.16)
        if style=='open':localize=localize or (proof_rest>=.40 and contrast>=.54)
        if style=='whole'or not localize:
            spans.append(text);continue
        if style=='single':indexes=[left+best]
        if style=='strong':
            indexes=[j for j in indexes if weak[j]>.72 or u['quantity'][j]>.64]or [left+best]
        if style=='together':
            pieces=[]
            for j in indexes:
                if pieces and j==pieces[-1][1]+1:pieces[-1]=(pieces[-1][0],j)
                else:pieces.append((j,j))
            out=[(int(b[l][0]),int(b[r][1]))for l,r in pieces]
        else:
            out=[tuple(map(int,b[j]))for j in indexes]
        spans.append(out)
    return spans


def infer(m,z,config):
    series=stack(m,z)
    strength=risk(m,z,series,config['gate'])
    local=stage(m,z,series,config['heuristic'])
    regions=decode(m,z,series,local,**config['shape'])
    return strength,[s if p>=config['threshold']else []for s,p in zip(regions,strength)]
