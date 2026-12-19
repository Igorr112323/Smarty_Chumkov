"""Validation only. A single joint choice per study, no outer predictions or labels."""
from collections import defaultdict
from spanver.mass_policy import locked,shortlist,add
from tools.mass_study import blocks,merged,signals,infer

def floor(rows,ids,base,more,extra):
    """Additional predictions only. C is already partly spent by the original gate."""
    from tools.extent_full5 import counts
    import numpy as np
    current=[list(x) for x in base]
    vectors=[np.asarray(counts(rows[i],b)) for i,b in zip(ids,base)]
    total=np.sum(vectors,axis=0)
    queue=sorted(((s['risk'],j,s) for j,z in enumerate(more) for s in z[:extra]),key=lambda q:-q[0])
    for score,j,s in queue:
        current[j].append(s)
        update=np.asarray(counts(rows[ids[j]],current[j]))
        total+=update-vectors[j]
        vectors[j]=update
        if total[4]>.325*(total[4]+total[6]) or total[8]>.37*(total[8]+total[10]):
            return float(np.nextafter(score,np.inf))
    return 0.

def options(stage,parent,rows,tables):
    if stage==3:
        return joint(parent,rows,tables)
    configs={'parent':parent}
    runs=defaultdict(list)
    floors=defaultdict(list)
    for k,(c,v) in blocks(rows,tables,'val',bool(parent['weight'])):
        cs=merged(rows,tables,c,parent['weight'])
        cbase=[locked(d,parent['cuts'][k]) for d in cs]
        csignals=signals(k,'c',c[1])
        for mode in ('votes','local','gate'):
            ranked=[shortlist(rows[i]['model_output'],tables[i],d,sig,b,mode)
                    for i,d,sig,b in zip(c[1],cs,csignals,cbase,strict=True)]
            for extra in (1,2,4):
                floors[mode,extra].append(floor(rows,c[1],cbase,ranked,extra))
        ds=merged(rows,tables,v,parent['weight'])
        signal=signals(k,'v',v[1])
        for d,sig in zip(ds,signal,strict=True):
            i=d['i']
            a=rows[i]['model_output']
            base=locked(d,parent['cuts'][k])
            runs['parent'].append((k,i,base))
            for mode in ('votes','local','gate'):
                more=shortlist(a,tables[i],d,sig,base,mode)
                for extra in (1,2,4):
                    for t in range(10,86,2):
                        key=f'{mode}+{extra}@{t}'
                        cfg=configs.setdefault(key,dict(parent,stage=2,mode=mode,extra=extra,minimum=t/100,floors=floors[mode,extra]))
                        runs[key].append((k,i,add(base,more,cfg,k)))
        print('reserve val',k,flush=True)
    return configs,runs,'parent'
