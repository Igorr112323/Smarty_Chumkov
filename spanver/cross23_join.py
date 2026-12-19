"""Two honest views of a document. All operators are symmetric under the view swap."""
from .claim_policy import overlap
from .pivot_syntax import pieces,clean
from .cross23_policy import analyze
import math,re
def clip(z):return min(.6,max(-.6,z))
def nearest(words,l,h):
    return (next((x for x,y in reversed(words) if x<=l),0),next((y for x,y in words if y>=h),words[-1][1]))
def build(a,p,u,p2,u2):
    force=p['forced']
    if force:return {'force':force}
    r=analyze(a,p,u);s=analyze(a,p2,u2)
    views=[(p,r),(p2,s)]
    def reliability(q):
        b,w=q
        return clip(b['margin'])+.35*b['best'][1][0]+.25*w['strength']
    main,side=sorted(views,key=lambda q:(reliability(q),q[1]['orig']),reverse=True)
    best,h=main;alt,g=side
    c1,c2=h['orig'],g['orig']
    n=max(1,len(a));words=[(m.start(),m.end()-1) for m in re.finditer(r'\S+',a)]
    edges=pieces(a,r'[^,;:\n.!?]+[,;:.!?]*')
    def combine(x,y,t):
        return nearest(words,x[0]*t+y[0]*(1-t),x[1]*t+y[1]*(1-t))
    loc1,loc2=h['short'],g['short']
    concord=overlap(c1,c2)
    sample=[c1,c2,tuple(best['proposed']),tuple(alt['proposed']),h['bayes'],g['bayes']]
    mm=combine(c1,c2,.5)
    common=combine(c1,c2,.75)
    optimistic=combine(h['bayes'],g['bayes'],.5)
    mid=max(sample,key=lambda t:(sum(overlap(t,x) for x in sample),-abs(t[1]-t[0]-.64*n)))
    agreement=overlap(loc1,loc2)
    near=loc1 if h['sub']>=g['sub'] else loc2
    localized=near if agreement>=.5 and h['sub']+g['sub']>0 else mm
    opts={'mean':mm,'better':c1,'tilt':common,'center':mid,'bayes':optimistic,
       'deduced':combine(mm,optimistic,.66),'tight':min([c1,c2],key=lambda x:x[1]-x[0]),
       'local':localized,'choice':c1 if concord<.5 else mm,
       'risk':combine(mm,optimistic,.80 if reliability(main)<.5 else .40)}
    for tag in ('mean','tilt','better','choice','tight','local'):
        for side_ in ('left','right','both'):
            opts[tag+'-'+side_]=clean(a,opts[tag],edges,words,'phrase',side_)
    q=(clip(best['margin'])+clip(alt['margin']))*.5
    m0,m1=clip(best['margin']),clip(alt['margin'])
    g0,g1=h['logits'],g['logits']
    vote=.5*(best['votes']+alt['votes'])
    direct=.5*(h['strength']+g['strength'])
    logs={'mean':q,'low':min(m0,m1),'high':max(m0,m1),'winner':m0,'confidence':.5*q+.5*(direct-.4),
        'stability':q-.3*abs(m0-m1),'support':q+.15*(concord-.5),
        'complement':.7*q+.3*max(m0,m1)+.08*(vote-.5),
        'recovery':q+.20*agreement*max(0.,h['sub']+g['sub']),
        'votes':.5*(vote-.5)+.5*q}
    for k in g0:logs['avg-'+k]=(g0[k]+g1[k])*.5
    return dict(force=None,edges=opts,ratings=logs)
def emit(z,cfg):
    if z['force']:return z['force']
    return [z['edges'][cfg['edge']]] if z['ratings'][cfg['signal']]>=cfg['cut'] else []
