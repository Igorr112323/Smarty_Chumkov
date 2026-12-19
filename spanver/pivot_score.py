"""Two distinct predictions: whether to answer and where the unsupported claim starts."""
import math
from .claim_policy import overlap

def vec(x,keys):
    return [float(v) for g in keys for v in x[g]]
def posterior(x,model):
    values,avg,scale,weights=model
    v=sum(max(-4.,min(4.,(r-m)/s))*w for r,m,s,w in zip(x,avg,scale,weights,strict=True))
    return 1./(1.+math.exp(-max(-25.,min(25.,v+values))))
def score(p,x,parts,model):
    broad=posterior(vec(x,model['keys']),model['broad'])
    any_error=posterior(vec(x,model['keys']),model['any'])
    claims=[]
    for l,h,z in parts:
        chance=posterior(vec(z,model['local']),model['claim'])
        claims.append((chance,(l,h)))
    peak,region=max(claims,default=(0.,p['chosen']))
    novelty=max((r['bind'][-1] for l,h,r in parts),default=0)
    return dict(broad=broad,positive=any_error,local=peak,region=region,fact=novelty)

def decision(p,s,key):
    if not p['active']:return -1.
    broad=s['broad'];err=s['positive'];peak=s['local']
    region=s['region']
    aligned=overlap(region,p['chosen'])
    parent=overlap(p['parent'],p['chosen'])
    risk=.56*err+.44*max(broad,peak)
    if key=='answer':return err
    if key=='row':return .68*err+.32*broad
    if key=='conditional':
        return .60*err+.40*(broad if parent>=.5 else peak)
    if key=='risk':return risk
    if key=='local':return peak
    if key=='assured':
        return .35*err+.35*peak+.15*aligned+.15*s['fact']
    if key=='confirm':
        return .57*risk+.25*p['prior']+.18*p['quality']
    if key=='fresh':
        return .48*err+.22*peak+.30*min(1.,max(0.,p['alt']-p['prior']+.4))
    raise ValueError(key)

def decode(p,s,cfg):
    if not p['active']:return p['base']
    score=decision(p,s,cfg['signal'])
    if not p['base']:
        if score<cfg['restore'] or p['margin'] < -cfg['gap']:
            return []
        if s['fact'] and cfg['where']=='claim' or (cfg['where']=='claim' and s['local']>=s['broad']+.10):
            return [s['region']]
        return [p['chosen']]
    if score<cfg['remove'] and p['margin']<cfg['gap']:
        return []
    return p['base']
