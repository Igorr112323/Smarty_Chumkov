"""Preserve a broad match while allowing incomplete phrases to reach a clause endpoint."""
import re
from .cross23_jury import build,thresholds
from .claim_policy import overlap
from .pivot_syntax import pieces,clean
from .cross23_align import DENIAL,TRANS,tokenize,form
from .pivot_features import STOP
def options(a,d,p,post,cond,word,gate,rules):
    z=build(a,p,post,cond,word,gate,rules)
    if z['force'] or not z['selected']:return dict(force=z['force'] or [])
    e=z['edges'];x=e['protect']
    n=len(a);words=[(m.start(),m.end()-1) for m in re.finditer(r'\S+',a)] or [(0,n-1)]
    clauses=pieces(a,r'[^,;:\n.!?]+[,;:.!?]*')
    sentences=pieces(a,r'[^;.!?\n]+[;.!?]*')
    g,f,toks,lr=word
    prior,tree,rank=cond
    global_error=.25*(prior[2]+tree[2]+g[1]+f[2])
    def valid(q):return 0<=q[0]<=q[1]<n and 2*(q[1]-q[0]+1)>=n
    def complete(q):return q if valid(q) else x
    def closest(q):
        return min(words,key=lambda w:abs(w[0]-q[0]))[0],min(words,key=lambda w:abs(w[1]-q[1]))[1]
    def move(side):
        w=x[1]-x[0]
        end=words[-1][1]
        alt=(0,w) if side=='start' else (end-w,end)
        diff=abs(x[0]-alt[0])
        q=closest(alt)
        if not valid(q):
            q=(0,next((h for l,h in words if h>=w),w)) if side=='start' else (max([0]+[l for l,h in words if l<=end-w]),end)
        return complete(q),diff/n
    left,dl=move('start');right,dr=move('end')
    offered={'original':x}
    for u,parts in [('clause',clauses),('sentence',sentences)]:
        for mode in ('single','phrase','edge'):
            for side in ('left','right','both'):
                q=clean(a,x,parts,words,mode,side)
                offered[u+'-'+mode+'-'+side]=complete(q)
    for k in (.05,.12,.22):
        offered['start'+str(k)]=left if dl<=k else x
        offered['end'+str(k)]=right if dr<=k else x
        offered['nearest'+str(k)]=(left if dl<=dr else right) if min(dl,dr)<=k else x
    local=[(tuple(t),v) for t,v in rank if .12*n<t[1]+1-t[0]<.50*n]
    if local:
        def score(it):
            t,(a0,a1)=it
            return .60*a0+.22*a1+.09*overlap(t,p['local']['region'])+.09*overlap(t,p['short'][0])
        fav=max(local,key=score)[0]
        mid=(fav[0]+fav[1])/2;w=x[1]-x[0]
        start=max(0,min(n-1-w,mid-w/2))
        align=complete(closest((start,start+w)))
        spots=[x,left,right,align]+list(offered.values())
        best=max(spots,key=lambda y:.68*overlap(y,fav)+.32*overlap(y,x))
        bridge=best if overlap(x,fav)<.5<=overlap(best,fav) else x
        offered.update(shared=bridge,conservative=bridge if overlap(x,bridge)>.72 else x,
            endclaim=bridge if fav[1]+1>.9*n or fav[0]<.1*n else x)
    else:offered.update(shared=x,conservative=x,endclaim=x)
    # The presence of a term in a refusal is not evidence that an assertion was invented.
    m=DENIAL.search(a)
    pure=m and not TRANS.search(a,m.end()) and len(sentences)<=1
    dd={form(s) for l,h,s in tokenize(d) if len(s)>2 and s not in STOP}
    aa=[form(s) for l,h,s in tokenize(a) if len(s)>2 and s not in STOP]
    frac=sum(t in dd for t in aa)/max(1,len(aa))
    flags=dict(none=False,declined=bool(pure),absent=bool(pure and frac<.5),unsupported=bool(pure and frac<.75),
          identical=bool(aa and frac==1. and len(sentences)==1 and not m),copy=a.strip().lower() in d.lower(),
          clear=bool(pure and global_error<.30),dense=bool(frac>.88 and global_error<.20 and len(sentences)==1))
    return dict(force=None,edges=offered,flags=flags,ratings=z['ratings'])
def emit(o,cfg):
    if o['force'] is not None:return o['force']
    if o['flags'][cfg['veto']] or o['ratings'][cfg['signal']]<cfg['cut']:return []
    return [o['edges'][cfg['edge']]]
