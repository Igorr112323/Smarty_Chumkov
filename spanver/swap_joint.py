"""Pool calibrated margins and choose one spatially supported interval in the same decision."""
from statistics import median
from .swap_budget import suggestion
from .swap_policy import active,overlap
from .swap_cover import alternatives,decide
from .swap_units import units,localize

FAMILIES=('mix','length','clean','unanimous','evidence','budget','corroborate',
          'limited','two_pass','ranked','compete','priority')
def context(a,d,seq,z,c,base,o,rules,k):
    if not o:
        return None
    scores=[];margins={}
    for name in FAMILIES:
        cfg=rules[name]
        raw,lr=suggestion(z,c,base,o,name,cfg['w'])
        delta=raw-cfg['cuts'][k]
        margins[name]=(delta,lr)
        scores.append((max(-.25,min(.25,delta)),lr))
    anchors=list(dict.fromkeys(lr for s,lr in scores))
    support=[(max(0.,s+.12),lr) for s,lr in scores]
    def spatial(edge):
        return sum(w*overlap(edge,lr) for w,lr in support)
    edge=max(anchors,key=spatial)
    same=scores[1][1]
    seq=units(a,d,c,seq)
    full=(0,len(a)-1)
    opts=alternatives(a,seq,c,[full]) if full in anchors else []
    r=active(c)
    base_votes=sum(s>=0 for s,lr in scores)/len(scores)
    avg=sum(s for s,lr in scores)/len(scores)
    mid=median(s for s,lr in scores)
    agreement=sum(overlap(edge,x)>=.5 for _,x in scores)/len(scores)
    prior=max(-.25,min(.25,r['margin']))
    majority=.32*(base_votes-.50)
    mix=.35*avg+.35*mid+.30*majority
    # Use jointly confirmed signals. Combine margin with inter-detector agreement.
    bids=dict(mean=avg,median=mid,vote=majority+.15*avg,pooled=mix,
        anchored=.50*mix+.50*prior,stable=.65*mix+.35*scores[-1][0]+.04*(r['signals']-2),
        group=.55*mix+.45*sum(v for v,x in scores[6:9])/3,
        coherent=mix+.08*(agreement-.5),guarded=mix+.06*(r['signals']-2)-.10*r['cost'])
    return dict(margins=margins,whole=full,seq=seq,alts=opts,bids=bids,same=same,edge=edge)

def boundary(ctx,cfg):
    if not ctx:
        return None
    lr=ctx[cfg['source']]
    if lr!=ctx['whole']:
        return lr
    if cfg['policy']=='unit':
        new=localize(ctx['seq'],[lr],'agreement',.12)
        return new[1][0] if new and new[0]>=.27 else lr
    if cfg['policy']=='full':
        return lr
    rule=dict(mode=cfg['policy'],cut=cfg['cut'],minimum=cfg['minimum'],grid=cfg['grid'])
    return decide(ctx['alts'],[lr],rule)[0]

def offer(ctx,rule):
    if not ctx:
        return None
    return ctx['bids'][rule['method']],boundary(ctx,rule)

def reserve(ctx,rule):
    if not ctx:
        return None
    name=rule['method']
    if name in ctx['margins']:
        score,lr=ctx['margins'][name]
        if lr==ctx['whole']:
            lr=decide(ctx['alts'],[lr],rule)[0]
        return score,lr
    return offer(ctx,rule)
