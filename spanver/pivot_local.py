"""Score individual claims, then protect a full-answer match by keeping at least half."""
from .claim_policy import overlap
def strength(x,kind):
    b=x['bind'];q=x['phrase'];l=x['lm'];n=x['nli']
    binding=min(1.,.75*b[-1]+.30*b[1]+.18*b[2]+.12*b[7]+.16*b[8]+.14*b[9])
    continuity=.27*q[1]+.23*q[3]+.21*(1-q[8])+.18*q[5]+.11*q[7]
    surprise=.55*l[7]+.28*min(1.,l[4]/7)+.17*min(1.,l[3]/12.)
    entail=.65*n[-1]+.35*(1-max(0.,n[-2]))
    total=.27*binding+.23*continuity+.20*surprise+.30*entail
    return dict(bind=binding,phrase=continuity,lm=surprise,nli=entail,mixed=total)[kind]
def segment(parts,base,mode):
    if not base['active'] or len(parts)<2:
        return []
    lo,hi=base['edge']
    seg=[(a,b,strength(v,mode)) for a,b,v in parts if a>=lo and b<=hi]
    if len(seg)<2:
        return []
    n=hi-lo+1
    vals=[]
    for j in range(len(seg)):
        for k in range(j,len(seg)):
            if j==0 and k==len(seg)-1:
                continue
            l,h=seg[j][0],seg[k][1]
            p=(h-l+1)/n
            left=[z[2] for z in seg[:j]+seg[k+1:]]
            mid=[z[2] for z in seg[j:k+1]]
            diff=.55*sum(mid)/len(mid)+.45*max(mid)-.65*sum(left)/len(left)-.35*max(left)
            vals.append((diff-.085*p,p,(l,h)))
    return vals
def choose(items,base,cfg):
    if not base['base'] or not items:return base['base']
    best=max((r for r in items if r[1]>=cfg['keep']),default=None)
    return [best[2]] if best and best[0]>=cfg['min'] else base['base']
def invent(parts,base,mode):
    hits=[(x['bind'][6],x['bind'][3],l,h) for l,h,x in parts if x['bind'][-1]]
    if not hits:return base['base']
    _,absent,l,h=max(hits)
    if mode=='vacant' and base['base']:return base['base']
    if mode=='new' and not absent:return base['base']
    return [(l,h)]
