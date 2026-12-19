"""Factorial transfer experiment with fixed calibration heads, operating points, localization."""
import sys
from pathlib import Path
from tools.pivot_lab import view,pair,finish,freeze,evaluate,path,utility
from tools.pivot_prepare import cache,read
from spanver.pivot_rescue import restoration,feature,final
from spanver.pivot_local import segment,choose
from spanver.pivot_score import decode

def run(outer):
    tag='t' if outer else 'v'
    m,bags=view(tag);ref=pair(m,bags,outer)
    rank=read(path('rank'))['plans'];rescue=read(path('rescue'))['plans']
    loc=read(path('local'))['plans']['overall']['cfg']
    scores={**cache('scores-'+tag),**cache('transfer-'+tag)}
    models=read(Path('tools/pivot_rescue_heads.json'))
    regions=[]
    for k,i,p,x,parts in bags:
        q=dict(p,base=[p['chosen']]) if p['active'] else p
        regions.append(choose(segment(parts,q,loc['mode']),q,loc))
    def apply(cfg):
        key=cfg['head'];policy=cfg['policy']
        pool=scores[key]
        if policy in ('fixed-all','all'):
            return [decode(b[2],s,rank[policy]['cfg']) for b,s in zip(bags,pool)]
        out=[]
        choice=rescue[policy]['cfg']
        for (k,i,p,x,parts),s,e in zip(bags,pool,regions):
            point=feature(p,x,parts,s)
            value=restoration(p,point,models[k],choice['mode'])
            out.append(final(p,e if choice['where']=='val' else [p['chosen']],value,choice['cuts'][k]))
        return out
    if outer:return finish('transfer',m,bags,ref,apply)
    plans={}
    for policy in ('fixed-all','all','strict','overall','learn-standard','fixed-weak-missed'):
        for key in ('all','extra','terra','plus'):
            cfg=dict(head=key,policy=policy)
            d=evaluate(m,bags,ref,apply(cfg))
            plans[policy+'-'+key]=dict(d,cfg=cfg)
    name=max((k for k,v in plans.items() if v['valid']),key=lambda k:(plans[k]['strict'],utility(plans[k])))
    freeze('transfer',ref,plans,name)
if __name__=='__main__':run('--final' in sys.argv)
