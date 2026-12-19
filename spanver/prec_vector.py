"""Dense NLI features and a separate gate for response-level risk."""
import numpy as np
from .prec_policy import produce,score

def features(z,lex):
    z=np.asarray(z,dtype=np.float32)
    if not len(z):
        return []
    x=np.asarray(lex,dtype=np.float32)
    # Candidate-specific hidden states plus a residual against other spans of this response.
    cls,ans,diff,mid=np.split(z,4,axis=1)
    return np.column_stack([x,cls,ans,diff,mid,ans-ans.mean(axis=0),diff-diff.mean(axis=0)])

def posterior(x,model):
    if not len(x):
        return []
    scores=np.asarray(x)@np.asarray(model['w'])+np.asarray(model['b'])
    return (1./(1.+np.exp(-np.clip(scores,-32.,32.)))).tolist()

def propose(ctx,cands,post,learned,cfg):
    name=cfg['how']
    choices=[]
    for c,b,dense in zip(cands,post,learned,strict=True):
        lin,tree,pure,whole=b
        hit,inside,positive=dense
        quality=.50*lin+.50*tree
        local=.5*(c['quality']+c['rank'])+.08*c['agree']
        meta=.50*quality+.16*pure+.34*local
        gate=.50*positive+.25*ctx['active']+.25*ctx['avg']
        support=.60*hit+.25*inside+.15*gate
        if name=='latent':
            s=support
        elif name=='product':
            s=max(.0,meta*support)**.5
        elif name=='blend':
            s=.74*meta+.26*support
        elif name=='rescue':
            s=.53*meta+.27*support+.20*gate+.04*c['agree']
        elif name=='residual':
            s=.57*local+.43*support
        elif name=='gate':
            s=.56*meta+.44*gate
        elif name=='prior':
            s=meta
        else:
            raise ValueError(name)
        price=1-(pure if name=='prior' else .64*pure+.36*inside)
        s-=cfg['cost']*price*min(2.,(c['h']-c['l']+1)/220)**.65
        s-=.09*ctx['refusal']
        choices.append((float(s),produce(c)))
    return max(choices,key=lambda z:z[0],default=None)
