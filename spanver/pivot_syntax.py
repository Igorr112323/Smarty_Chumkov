"""Complete dangling claims using clause boundaries, or aggregate interval votes."""
from .pivot_trim import prepare
from .pivot_conf import measures,decision
from .pivot_target import output
from .claim_policy import overlap
from statistics import median
import re

def pieces(a,pattern):
    parts=[]
    for m in re.finditer(pattern,a):
        if not m[0].strip():continue
        l=m.start()+len(m[0])-len(m[0].lstrip())
        h=m.end()-1-len(m[0])+len(m[0].rstrip())
        parts.append((l,h))
    return parts
def compile_views(e,rows,f):
    s=prepare(e,rows,f)
    byname={}
    for n,z in e.books['conf'].items():
        cfg=z
        r=measures(e,s,rows,cfg['parent'])
        byname[n]=decision(e,s,r,f,cfg)
    a=e.a
    return byname,{'unit':pieces(a,r'[^,;:\n.!?]+[,;:.!?]*'),'sentence':pieces(a,r'[^.!?\n]+[.!?]*')},s[3]
def clean(a,lr,pieces,words,mode,side):
    l,h=lr
    def move(idx,i):
        j=next(((x,y) for x,y in pieces if x<=idx<=y),None)
        if not j:return idx
        endpoint=j[i]
        if mode=='all':return endpoint
        k=sum(1 for x,y in words if x>=min(endpoint,idx) and y<=max(endpoint,idx))
        if mode=='single' and k<=1:return endpoint
        if mode=='phrase' and 2*abs(endpoint-idx)<=j[1]-j[0]+1:return endpoint
        if mode=='edge' and (endpoint in (0,len(a)-1) or a[j[1]] in '.!?'):return endpoint
        return idx
    return move(l,0) if side!='right' else l,move(h,1) if side!='left' else h
def join(e,view,f,cfg):
    if f:return f
    seq,edges,words=view
    names=cfg['parents']
    coords=[seq[k][0] for k in names if seq[k]]
    if len(coords)<cfg['votes']:return []
    if len(coords)==1:lr=coords[0]
    elif cfg['vote_rule']=='medoid':
        lr=max(coords,key=lambda z:sum(overlap(z,b) for b in coords))
    else:
        lr=[int(median(c)) for c in zip(*coords)]
        lr=(next((x for x,y in reversed(words) if x<=lr[0]),lr[0]),
             next((y for x,y in words if y>=lr[1]),lr[1]))
    if cfg['mode']=='raw':return [lr]
    return [clean(e.a,lr,edges[cfg['boundary']],words,cfg['mode'],cfg['side'])]
