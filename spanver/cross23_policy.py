"""Offline re-ranking from alternate support and interval posteriors."""
from .claim_policy import overlap
from .pivot_features import claims
import math,re

def analyze(a,p,post):
    n=max(1,len(a))
    orig=tuple((p['safe'] or [p['old']])[0])
    if not post:post=[(orig,(0.,0.,0.))]
    guesses=[tuple(lr) for lr,_ in post];probs=[s for _,s in post]
    full=max(range(len(post)),key=lambda i:guesses[i][1]-guesses[i][0])
    def size(i):return (guesses[i][1]+1-guesses[i][0])/n
    def evidence(i):return .50*probs[i][0]+.32*probs[i][1]+.18*probs[i][2]
    weak=[i for i in range(len(post)) if size(i)<.5 and guesses[i][1]-guesses[i][0]>=12]
    natural=set((l,h) for l,h,_ in claims(a))
    broad=evidence(full);whole=p['full'][0]
    def loc(i):
        x=guesses[i]
        return evidence(i)+.055*(x in natural)+.035*overlap(x,p['short'][0])+.035*overlap(x,p['local']['region'])
    sub=max(weak,key=loc,default=full)
    top=max(range(len(post)),key=evidence)
    short=guesses[sub];best=guesses[top];q=probs[sub]
    sup=overlap(short,p['short'][0]);agree=overlap(short,p['local']['region'])
    joint=(loc(sub)-broad)+.45*(p['short'][1][0]-whole)+.15*(p['sty'][2]-p['sty'][1])
    # Approximate mass of plausible reference intervals, including full-answer labels.
    chosen=sorted(set([top,full,sub]+sorted(range(len(post)),key=lambda k:probs[k][1],reverse=True)[:8]))
    mass=[(guesses[i],(probs[i][1]+.015)**2*(2 if i==full else 1.)) for i in chosen]
    denom=sum(u for r,u in mass)
    def gain(lr):
        return sum(w for x,w in mass if overlap(lr,x)>=.50)/denom
    def best_support(lr):
        j=max(chosen,key=lambda z:overlap(lr,guesses[z]))
        return evidence(j)*overlap(lr,guesses[j])
    candidates=list(dict.fromkeys([orig,tuple(p['best'][0]),tuple(p['proposed'])]+[guesses[j] for j in chosen]))
    candidates=[x for x in candidates if 0<=x[0]<=x[1]<n]
    bayes=max(candidates,key=lambda lr:gain(lr)+.30*best_support(lr)+.15*overlap(lr,orig)-.08*(lr[1]+1-lr[0])/n)
    score=evidence(top)
    direct=.55*score+.25*p['best'][1][0]+.20*p['sty'][0]
    coherence=.5*sup+.5*agree
    hints=sum(t for t in (score>.40,p['sty'][0]>.4,p['best'][1][0]>.25,p['local']['positive']>.4,p['med']>-.10))
    anchor=.5*p['margin']+.30*(direct-.35)+.20*(p['votes']-.5)
    logits={'independent':direct,'mixed':anchor,'joint':.60*p['margin']+.32*(score-.40)+.08*(hints-2.),
         'contact':.45*p['margin']+.40*(direct-.35)+.15*(coherence-.45),
         'product':direct*max(.01,min(1.,.55+p['margin'])),
         'broad':.45*p['margin']+.35*(broad-.30)+.20*(p['sty'][1]-.25),
         'reliable':.5*p['margin']+.25*(direct-.35)+.25*(p['floor']+.1),
         'rescue':.4*p['margin']+.35*(score-.37)+.25*(p['best'][1][0]-.20)}
    return dict(orig=orig,short=short,top=best,bayes=bayes,sub=joint,sup=sup,agree=agree,coherence=coherence,
                shift=gain(bayes)-gain(orig),strength=direct,logits=logits,hints=hints)
def edge(r,method,cut):
    if method=='none':return r['orig']
    if method=='mass':return r['bayes'] if r['shift']>cut else r['orig']
    if method=='posterior':return r['top'] if r['sub']>=cut else r['orig']
    if method=='two' and max(r['sup'],r['agree'])<.5:return r['orig']
    if method=='three' and min(r['sup'],r['agree'])<.5:return r['orig']
    return r['short'] if r['sub']>=cut else r['orig']
def rating(p,r,method):
    if p['forced']:return None
    if method.startswith('plus-'):
        if p['safe']:return None
        name=method[5:]
        if r['hints']<2:return None
        return r['logits'][name]
    return r['logits'][method]
def decide(p,r,cfg):
    if p['forced']:return p['forced']
    lr=edge(r,cfg['method'],cfg['adv'])
    if cfg['signal']=='fixed':return [lr] if p['safe'] else []
    q=rating(p,r,cfg['signal'])
    if q is None:return [lr] if p['safe'] else []
    return [lr] if q>=cfg['threshold'] else []
