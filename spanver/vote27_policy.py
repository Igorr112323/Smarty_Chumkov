"""Predict the incremental utility of moving an anchor, then check whether to emit."""
from .steady24_policy import previous
from .pivot_features import terms
from .support_windows import _HEADER
from .claim_policy import overlap
from .pivot_syntax import pieces
from statistics import mean
import numpy as np
import re

def profile(a,d,z,blend,group,cov,prior):
    old=previous(z,prior)
    if z['force']:return dict(force=old)
    n=len(a)
    anchor=tuple(z['edge'][prior['edge']])
    voters=[tuple(g[item]) for g in group for item in ['loc','short']]
    voters+=[tuple(z['component']),tuple(z['lexical'])]
    labels=[anchor,tuple(blend['focus']),tuple(blend['local']),tuple(blend['short'])]
    labels.extend(tuple(blend['edges'][s]) for s in ['shared','average','phrase','atomic','risk'])
    spans=[s for s in pieces(a,r'[^;.!?\n]+[;.!?]*') if s[1]-s[0]>12]
    if len(spans)>1:labels.extend([spans[0],spans[-1]])
    ws=[(m.start(),m.end()-1) for m in re.finditer(r'\S+',a)]
    if ws:
        half=(n+1)//2
        left=next((r for l,r in ws if r+1>=half),n-1)
        right=next((l for l,r in reversed(ws) if n-l>=half),0)
        labels.extend([(0,left),(right,n-1)])
    intervals=list(dict.fromkeys(y for y in labels if 0<=y[0]<=y[1]<n and y[1]-y[0]+1>=.1*n))
    if anchor not in intervals:intervals.insert(0,anchor)
    clean=_HEADER.sub(' ',d)
    source=set(terms(clean))
    parts=[set(terms(clean[l:h+1])) for l,h in pieces(clean,r'[^;.!?\n]+[;.!?]*')]
    miss=mean(t[3] for t in cov)
    broad=mean([blend['broad'],z['b'],cov[0][1],cov[1][1]])
    local=mean([blend['partial'],z['partial'],cov[0][2],cov[1][2]])
    risk=mean([z['prior'],z['style'],z['topic'],blend['prob'],cov[0][0],cov[1][0]])
    rates=[float(z['admitted']),z['rate'].get('soft',0.),z['votes'],z['margin'],float(z['pure']),
           z['frac'],float(z['same']),float(bool(old)),risk,broad,local,miss,
           z['claim'],blend['consensus'],blend['sharp'],blend['unique'],blend['confidence'],
           n/400,len(spans)/5,float(n<150),float(len(spans)==1)]
    def features(y):
        l,h=y;w=(h+1-l)/n;wide=float(w>=.5)
        content=set(terms(a[l:h+1]))
        unseen=len(content-source)/max(1,len(content))
        support=max((len(s&content) for s in parts),default=0)/max(1,len(content))
        strength=[overlap(y,b) for b in voters]
        vote=mean(s>=.5 for s in strength)
        value=[w,wide,w>=.8,l/n,(n-1-h)/n,l==0,h==n-1,y==anchor,
               overlap(y,anchor),y in spans,mean(strength),vote,max(strength),
               overlap(y,blend['short']),overlap(y,z['component']),overlap(y,z['lexical']),
               unseen,support,wide*broad,wide*local,wide*miss,local*vote,local*unseen,
               local*support,w*broad,w*risk,wide*float(z['pure'])]
        return list(map(float,value))
    return dict(force=None,old=old,options=intervals,X=[features(y) for y in intervals],gate=rates,
                block=z['same'] or a.strip().lower() in clean.lower())
def forecast(x,model):
    mean_,scale,b,w=model
    return float(b+np.clip((np.asarray(x)-mean_)/scale,-3.,3.)@w)
def decide(z,model,mode='complete'):
    if z['force'] is not None:return z['force']
    if mode=='prior':return z['old']
    x=np.asarray(z['X'])
    values=[forecast(v,model['move']) if j else 0. for j,v in enumerate(x-x[0])]
    j=int(np.argmax(values))
    if values[j]<.075:j=0
    take=bool(z['old'])
    if mode=='complete':
        gain=forecast(z['gate'],model['gate'])+max(0.,values[j])
        if take and gain<-.08:take=False
        if not take and gain>.13 and not z['block']:take=True
    return [z['options'][j]] if take else []
