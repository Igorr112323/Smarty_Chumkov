from tools.pivot_lab import path,view,cache,read,pair,metric
from spanver.pivot_runtime import Example
from pathlib import Path
def books(names):
    return {n:{k:p['cfg'] for k,p in read(path(n))['plans'].items()} for n in names}
def inputs(tag,geo=False,more=()):
    m,bags=view(tag);ref=pair(m,bags,tag=='t')
    obs={**cache('scores-'+tag),**cache('transfer-'+tag)}
    styles=cache('style-'+tag)
    offers=cache('regions-'+tag) if geo else [None for b in bags]
    rules=books(('local','rank','rescue','transfer','style',*more))
    heads=read(Path('tools/pivot_rescue_heads.json'))
    examples=[Example(m.rows[i]['model_output'],p,x,parts,{key:vals[j] for key,vals in obs.items()},
            styles[j],rules,heads,k,offers[j]) for j,(k,i,p,x,parts) in enumerate(bags)]
    return m,bags,ref,examples
