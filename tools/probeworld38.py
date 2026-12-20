"""Load per-pair activations only when a readout requires them."""
import json
from tools.scoreboard38 import REPORT

def needed(members):
    keys=set().union(*(set(q)for q in members.values()))
    for name in sorted(keys):
        meta=json.loads((REPORT/('export-'+name+'.json')).read_bytes())
        if set(meta.get('blocks',[]))&{'states','difference','mid','last','align','contrast'}:return True
    return False

def masked(members):
    for name in sorted(set().union(*(set(q)for q in members.values()))):
        meta=json.loads((REPORT/('export-'+name+'.json')).read_bytes())
        if str(meta.get('style','')).startswith('mask_'):return True
    return False

def extend(worlds,members):
    hidden=needed(members)
    mask=masked(members)
    if not (hidden or mask):return
    from tools.senses38 import get
    from tools.encode38 import load
    from tools.channels38 import subset
    from spanver.probe38 import expand
    import numpy as np
    rows=worlds['train'][0]+worlds['val'][0]
    m=load('gold',['top-224n'],rows)
    from tools.masked38 import take
    def more(group,rows,m):
        if hidden:m=expand(m,get(group,rows,m))
        if mask:m=take(group,rows,m)
        return m
    full=more('gold',rows,m)
    nr=len(worlds['train'][0])
    for k,(r,base,z,h)in list(worlds.items()):
        if k in ('train','val'):
            ids=np.arange(nr)if k=='train'else np.arange(nr,len(rows))
            model=subset(full,ids)
        else:
            model=more(k,r,base)
        for name in ('I','F','B'):assert np.array_equal(model[name],base[name])
        worlds[k]=r,model,z,h
