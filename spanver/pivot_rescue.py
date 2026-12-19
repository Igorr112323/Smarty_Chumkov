"""Predict a correct first item conditional on its weak signals, not a document-level error."""
from .pivot_score import posterior
from .pivot_local import strength
from .claim_policy import overlap
def fact_slot(parts):
    for l,h,z in parts:
        b=z['bind']
        if not (b[-1] and b[3] and b[5] and b[4] and h-l<=150):
            continue
        # A precise new measurement must be anchored by another grounded statement.
        if any(r['phrase'][8]>=.70 and r['phrase'][6]>=.25 and r['phrase'][0]<=.20
             for u,v,r in parts if l!=u):
            return [(l,h)]
    return None

def feature(p,x,parts,s):
    if not p['active']:return None
    risk=s['positive'];broad=s['broad'];local=s['local']
    b=x['bind'];q=x['phrase'];l=x['lm'];h=x['shape']
    votes=p['votes']
    full=p['edge'][0]==0 and p['edge'][1]>=max((v for _,v,z in parts),default=0)
    match=overlap(s['region'],p['chosen'])
    a=[p[k] for k in ['margin','prior_margin','prior','alt','quality','semantic','loc','hit','agree',
                               'pure','cost','evidence','second','signals']]
    a+=[float(full),p['refusal'],max(votes),min(votes),sum(v>=0 for v in votes)/len(votes)]
    link=[risk,broad,local,match,local*match,full*broad,max(broad,local),risk-p['prior'],s['fact']]
    extra=[b[1],b[2],b[7],b[8],q[0],q[2],q[5],q[6],q[9],l[7],l[4],h[0],h[4],h[5],h[7],h[8],
           max((strength(v,'phrase') for _,_,v in parts),default=0.),
           max((strength(v,'lm') for _,_,v in parts),default=0.)]
    return dict(old=a,learn=a+link,rich=a+link+extra,weak=link+extra)
def bid(p,point,model):
    z=posterior(point[model['view']],model['head'])
    return z-model['prior']
def restoration(p,point,models,mode):
    if not p['active']:return None
    key,rate=mode
    z=bid(p,point,models[key])
    return p['margin']+rate*z
def final(p,edges,margin,cut,forced=None):
    if forced:return forced
    if not p['active']:return p['base']
    return edges if margin>=cut else []
