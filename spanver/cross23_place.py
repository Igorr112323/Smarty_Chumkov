"""Select a local word run or a wide interval with strong support for one of its subclaims."""
import re,math
import numpy as np
from .cross23_policy import analyze
from .cross23_join import clip
from .claim_policy import overlap
from .pivot_syntax import clean,pieces

def build(a,p,post,aligned):
    if p['forced']:return dict(force=p['forced'])
    head,tree,token,lr=aligned
    r=analyze(a,p,post)
    orig=r['orig'];words=[(m.start(),m.end()-1) for m in re.finditer(r'\S+',a)]
    n=max(1,len(a))
    if not words:words=[(0,n-1)]
    tokens=np.array(token);offset=np.array(lr)
    lens=len(words);locs=(offset[:,0]+offset[:,1])*.5
    ends=np.array([y for x,y in words])
    bucket=np.minimum(np.searchsorted(ends,locs),lens-1)
    def accumulate(col):
        return np.r_[0.,np.cumsum(np.bincount(bucket,weights=col,minlength=lens))]
    z=accumulate(tokens[:,0]);v=accumulate(tokens[:,1]);mass=accumulate(np.ones(len(locs)))
    # Evaluate all starts and a small set of lengths in characters. The paired end always ends a word.
    ranges=[]
    for size in (.095,.16,.23,.32,.41,.5,.56,.66,.76,.88,1.):
        stop=np.searchsorted(ends,np.array([x for x,y in words])+math.ceil(n*size)-1)
        ranges.extend((k,int(j)) for k,j in enumerate(stop) if j<lens)
    ix=np.asarray(ranges if ranges else [(0,lens-1)],int)
    i,j=ix.T;j=j+1
    l=np.array([x for x,y in words])[i];h=ends[j-1]
    frac=(h-l+1)/n
    def calc(q):
        return (q[j]-q[i])/np.maximum(1,mass[j]-mass[i])
    def iou(x):
        return np.maximum(0,np.minimum(h,x[1])-np.maximum(l,x[0])+1)/(np.maximum(h,x[1])-np.minimum(l,x[0])+1)
    def choose(scores,mask):
        if not mask.any():return orig,0.
        idx=np.argmax(np.where(mask,scores,-np.inf))
        return (int(l[idx]),int(h[idx])),float(scores[idx])
    pure=calc(z);prob=calc(v);wide=frac>=.50
    loc=(pure-.28)*np.sqrt(frac)+.075*iou(r['short'])+.040*iou(p['short'][0])+.025*iou(p['local']['region'])
    small,peak=choose(loc,(frac<.5)&(mass[j]-mass[i]>=2))
    lines=pieces(a,r'[^,;:\n.!?]+[,;:.!?]*')
    phrase=clean(a,small,lines,words,'phrase','both')
    broad=.48*head[1]+.52*tree[2]
    sub=.48*head[2]+.52*tree[1]
    anyp=.48*head[0]+.52*(1-tree[0])
    ratio=sub/max(1.e-7,broad+sub)
    sharp=ratio*.58+peak*.80
    rel=iou(small)
    benefit=.60*rel+.40*(rel>=.50)
    certainty=.55*broad+.25*p['sty'][1]+.20*p['full'][0]
    quality=.50*prob+.20*pure+.27*benefit+.03*iou(orig)
    def window(size):
        g=quality-1.2*np.abs(frac-size)
        return choose(g,wide)[0]
    best=window(.50)
    # Prefer an interval that can still match a long label. Expand only on stronger evidence.
    flex=window(min(.99,.50+max(0.,certainty-.19)*1.3))
    broadwin=window(min(.98,.50+max(0.,broad-.14)*1.5))
    cover=window(.5 if certainty<.35 else .84)
    def ratio_size(x):return (x[1]+1-x[0])/n
    same=window(max(.5,ratio_size(orig)))
    alt=choose(.12*iou(orig)+.15*prob+.35*benefit-.30*np.abs(frac-ratio_size(orig)),wide)[0]
    protect=alt if overlap(small,alt)>=.5 and overlap(small,orig)<.50 else orig
    tight=best if certainty<.30 else orig
    prefer=flex if certainty>=.38 else tight
    edges=dict(original=orig,shift=same,shorten=tight,cover=cover,flex=flex,focus=broadwin,
       protect=protect,prefer=prefer,min=best,partial=small if sharp>.50 else orig,
       phrase=phrase if sharp>.51 else orig,local=small if sharp>.60 else flex,
       high=orig if certainty>.28 else best,
       adjust=flex if ratio_size(orig)>.5 or not p['safe'] else orig)
    for t in (.42,.52,.62):
        edges['joint-'+str(t)]=small if sharp>t and max(overlap(small,r['short']),overlap(small,p['short'][0]))>.45 else protect
    for name,q in [('low',.18),('mid',.26),('high',.34)]:
        edges['window-'+name]=window(min(.96,.50+max(0.,certainty-q)*1.5))
    old=r['logits']['mixed'];m=clip(p['margin']);support=anyp-.36
    val=broad+sub*min(1.,max(.12,peak*2.))
    adj=val-.29
    votes=p['votes']-.5
    ratings=dict(align=val,overall=anyp,globalprob=broad,mixed=old,tree=tree[2]+.45*tree[1],
       hint=old+.18*adj,avg=.6*old+.4*adj,half=.5*m+.5*adj,prob=.60*old+.4*support,
       agree=.65*old+.20*support+.15*(p['floor']+.1),back=.80*old+.20*support,
       weak=old+.30*max(0.,support),fusion=.35*old+.40*adj+.25*(r['strength']-.35),
       strict=min(m,support),pool=.45*votes+.20*m+.35*adj,margin=m,
       max=max(old,adj-.1),combined=.5*adj+.25*old+.25*(p['sty'][0]-.35))
    return dict(force=None,edges=edges,ratings=ratings)

def emit(row,cfg):
    if row['force']:return row['force']
    return [row['edges'][cfg['edge']]] if row['ratings'][cfg['signal']]>=cfg['cut'] else []
