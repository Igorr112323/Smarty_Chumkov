"""Consensus of per-signal gates, each already calibrated only on validation."""
from statistics import mean,median
import re,math
from .cross23_guard import build as guarded
from .cross23_align import DENIAL,TRANS
from .claim_policy import overlap

FAMILIES=[
 ('density','joint','decline','plain','long','typical'),
 ('minimum','agreement','agree','votes','credible','adverse','active','stable'),
 ('robust','double','triple','dissenter'),
 ('context','novel','rescue','backup','flexible')]
def thresholds(book):
    return {k:book['rank-'+k]['cfg']['cut'] for gr in FAMILIES for k in gr}
def build(a,p,post,cond,word,gate,rules):
    z=guarded(a,p,post,cond,word,gate)
    if z['force'] or not z['selected']:return z
    r=z['ratings'];e=z['edges']
    value={k:r[k]-t for k,t in rules.items()}
    def fraction(group):return mean(float(value[k]>=0) for k in group)
    tally=[fraction(g) for g in FAMILIES]
    delta=[median(value[k] for k in g) for g in FAMILIES]
    avg=mean(tally);vote=fraction(value)
    mid=median(delta)
    soft=mean(min(1.,max(0.,.5+d*4.)) for d in delta)
    center=mean(delta)
    pure=DENIAL.search(a);flat=float(pure is not None and not TRANS.search(a,pure.end()) and a.count('.')<=1)
    prior,tree,ranking=cond
    g,f,w,lr=word
    loc=(prior[1]+g[2]+tree[1]+f[1])/4
    broad=(prior[2]+g[1]+tree[2]+f[2])/4
    confident=mean([1-tree[0],prior[0],1-f[0],g[0]])
    first=mean(tally[:2]);second=mean(tally[2:])
    penalty=1. if pure else 0.
    b=min(tally);new=median(tally)
    # Each family has a single vote regardless of the number of its variants.
    rates=dict(votes=vote,avg=avg,soft=soft,geometric=math.prod(t+.12 for t in tally)**.25,
       median=mid,min=b,first=first,second=second,local=tally[3],weight=.5*avg+.5*soft,
       tie=avg+.1*math.tanh(5*mid),unanimous=min(delta),center=center,
       corroborated=min(first,second)+.12*soft,balanced=new+.16*soft,
       weak=soft+.22*(avg-.5)-.1*flat,decline=avg-.24*penalty,trust=avg+.22*confident,
       retain=avg+.15*(float(bool(p['safe']))-.5),cautious=avg-.12*flat+.15*new,
       family=mean(float(t>=.5) for t in tally)+.10*soft,
       independent=.5*(tally[0]+tally[3]),consistency=.4*first+.6*second,
       majority=median([avg,soft,confident]),factual=soft+.15*(p['sty'][0]-.4)-.18*flat)
    anchor=e['protect'];front=e['front'];long=e['original']
    # Only retain a longer interval when the global probability or the vote is strong.
    options={k:e[k] for k in ('protect','front','secure','natural','expand','anchor','soft','short')}
    options.update(vote=long if min(tally)>.75 else anchor,high=front if avg>.72 else anchor,
        panel=e['secure'] if first>=second else anchor,united=long if avg>=.9 and broad>.32 else anchor,
        variable=anchor if confident<.40 else front,scale=anchor if broad<.29 else e['natural'])
    return dict(force=None,selected=True,ratings=rates,edges=options)
