"""Calibration-local evidence. This module has no identifiers, folds or labels."""
import math,re
import numpy as np
from .cross23_align import DENIAL,TRANS
from .cross23_snap import options
from .pivot_syntax import pieces,clean
from .pivot_features import terms
from .claim_policy import overlap
from .support_windows import _HEADER
def prepare(a,d,p,post,cond,word,gate,rules):
    if p['forced']:return dict(force=p['forced'])
    panel=options(a,d,p,post,cond,word,gate,rules)
    pr,forest,rank=cond
    g,f,t,lr=word
    prior=.25*(pr[0]+1-forest[0]+g[0]+1-f[0])
    b=.25*(pr[2]+forest[2]+g[1]+f[2])
    partial=.25*(pr[1]+forest[1]+g[2]+f[1])
    d=_HEADER.sub(' ',d)
    w=terms(a);doc=set(terms(d))
    frac=sum(t in doc for t in w)/max(1,len(w))
    deny=DENIAL.search(a)
    sentence=pieces(a,r'[^;.!?\n]+[;.!?]*')
    pure=bool(deny) and not TRANS.search(a,deny.end()) and len(sentence)<=1
    identical=bool(w and frac==1. and len(sentence)==1 and not deny)
    # A single document-centred fallback permits strong independent support to
    # admit an answer rejected by the old gate.
    n=len(a)
    x=tuple(p['old'])
    if 2*(x[1]-x[0]+1)<n:x=(0,n-1)
    if panel['force'] is not None:
        edge={k:x for k in ('original','end0.22','clause-phrase-right','nearest0.12','end0.12','shared')}
        rating={};admitted=False
    else:
        edge={k:panel['edges'][k] for k in ('original','end0.22','clause-phrase-right','nearest0.12','end0.12','shared')}
        rating=panel['ratings'];admitted=True
    # Treat a very weak margin as abstention instead of a negative probability.
    margin=max(-.5,min(.5,p['margin']))
    return dict(force=None,edge=edge,rate=rating,admitted=admitted,prior=prior,b=b,partial=partial,
                same=identical,pure=pure,frac=frac,margin=margin,votes=p['votes'],style=p['sty'][0],
                old=p['safe'],topic=p['local']['positive'],claim=p['best'][1][0],
                lexical=p['short'][0],component=p['local']['region'],support=[(u,v) for u,v in rank if 2*(u[1]+1-u[0])<n])

def previous(z,cfg):
    if z['force']:return z['force']
    if not z['admitted'] or z['same']:return []
    return [z['edge'][cfg['edge']]] if z['rate'][cfg['signal']]>=cfg['cut'] else []
