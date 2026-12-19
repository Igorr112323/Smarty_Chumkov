"""Independent treatments for abstention, deferral, misplaced intervals and omitted clauses."""
from .steady24_patch import features as alternative,emit
from .steady24_residual import features as residual
from .claim_policy import overlap
def collect(a,d,z,base,group,cov,patch):
    r=residual(a,d,z,base,group,cov,patch)
    if r['start'] and not z['force']:
        al=alternative(a,d,base,group,patch['parent'])
        for name in ('extra','paired'):
            if name in al['changes']:r['changes'][name]=al['changes'][name]
    return r
def history(cfg):
    seq=[]
    while cfg['method'] in ('stack','residual'):
        seq.append(cfg)
        cfg=cfg['parent']
    assert cfg['method']=='patch'
    return cfg,list(reversed(seq))
def apply(o,cfg):
    for rule in history(cfg)[1]:
        result=emit(o,rule)
        if result!=o['start']:return result
    return o['start']
def next_stage(o,cfg,names):
    pred=apply(o,cfg)
    return dict(start=pred,changes={k:v for k,v in o['changes'].items() if k in names and pred==o['start']})
