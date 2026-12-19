"""Apply one frozen decision. No fold index, data-set identifier or labels are accepted."""
from . import steady24_policy as state,steady24_vote as vote,steady24_blend as blend
from . import steady24_patch as patch,steady24_stack as layer,steady24_endpoints as outer

GROUPS={'full':['base','rbr','tydi','both'],'two':['base','both'],'transfer':['rbr','tydi']}
def sources(cfg):
    if cfg['method']=='previous':return []
    if cfg['method']=='vote':return [cfg['source']]
    return GROUPS[cfg['source']]
def decide(a,d,z,pred,cov,cfg):
    if z['force']:return z['force']
    name=cfg['method']
    if name=='previous':return state.previous(z,cfg)
    group=[vote.evidence(a,d,z,pred[n]) for n in sources(cfg)]
    if name=='vote':return vote.emit(group[0],cfg)
    base=blend.combine(a,d,z,group)
    if name=='blend':return vote.emit(base,cfg)
    if name=='patch':return patch.emit(patch.features(a,d,base,group,cfg['parent']),cfg)
    sub=cfg['parent'] if name=='endpoints' else cfg
    original,rules=layer.history(sub)
    records=layer.collect(a,d,z,base,group,cov,original)
    if name in ('stack','residual'):return layer.apply(records,cfg)
    if name=='endpoints':
        changes=outer.features(a,d,records,sub,base,group,cov)
        return outer.emit(changes,cfg)
    raise ValueError(name)
