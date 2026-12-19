"""A distribution over mutually exclusive explanations and a no-error state."""
import numpy as np
from .prec_policy import score,produce,bounds
from .claim_policy import overlap

def state(ctx,probs,post):
    cells=score(ctx,probs['tydi'])
    if not cells or ctx['direct'] is not None:
        return None
    lr=[(c['l'],c['h']) for c in cells]
    iou=np.array([[overlap(a,b) for a in lr] for b in lr])
    # Penalize repeated descriptions of the same region in the softmax normalizer.
    offset=-np.log((iou>=.5).sum(axis=1))
    x=[]
    for j,(r,u) in enumerate(zip(cells,post,strict=True)):
        lin,tree,pure,whole=u
        full=float(r['full'])
        size=(r['h']-r['l']+1)/200
        prior=[p[j] for p in probs.values()]
        x.append([1.,full,ctx['active'],ctx['broad'],ctx['spread'],float(ctx['refusal']),
            r['quality'],r['rank'],r['agree'],r['align'],r['g'],r['loc'],r['semantic'],
            r['r'],r['hit'],r['frac'],min(size,2),np.mean(prior),np.std(prior),
            r['prob'],lin,tree,pure,whole,full*whole,full*ctx['broad'],
            (1.-full)*ctx['spread'],r['votes']/3])
    return np.asarray(x),offset,iou,cells,post

def proposals(data,model):
    if data is None:
        return []
    x,off,iou,cells,post=data
    z=(x-np.array(model['mu']))/np.array(model['scale']) @ np.array(model['coef']) + off
    e=np.exp(np.clip(z,-40,40))
    probs=e/(1.+e.sum())
    soft=(iou>=.5) @ probs
    exact=iou @ probs
    result=[]
    for i,(c,t) in enumerate(zip(cells,post,strict=True)):
        lin,tree,pure,whole=t
        local=.48*tree+.52*lin
        risk=.40*local+.25*pure+.18*c['quality']+.17*c['rank']
        cost=(1-pure)*min(2.,(c['h']-c['l']+1)/210)**.65
        result.append(dict(cell=c,mass=float(soft[i]),exact=float(exact[i]),risk=risk,
                           cost=cost,top=float(probs[i]),pure=pure))
    return result

def ranking(options,mode,cost):
    def value(v):
        c=v['cell']
        mass=v['mass']
        prior=v['risk']
        scores={'map':v['top']+.20*prior,'medoid':.65*mass+.35*v['exact'],
            'mix':.36*mass+.64*prior+.045*c['agree'],
            'strict':(mass*prior)**.5+.05*c['agree'],
            'reserve':.15*mass+.85*prior+.085*c['agree'],
            'local':.24*v['exact']+.76*prior+.04*c['agree']+.06*c['loc']}
        return scores[mode]-cost*v['cost']
    return sorted([(float(value(v)),produce(v['cell'])) for v in options],
                  key=lambda x:x[0],reverse=True)

def decode(ctx,items,cut,extra):
    if ctx['direct'] is not None:
        return ctx['base']
    if not items or items[0][0]<cut:
        return []
    best=items[0][1]
    if extra is not None:
        for s,other in items[1:]:
            if s<cut+extra:
                break
            if overlap(bounds(other),bounds(best))==0:
                return sorted([best,other],key=bounds)
    return [best]
