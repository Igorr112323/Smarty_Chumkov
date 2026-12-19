"""Descriptive paired document bootstrap, conditional on existing cross-fit coordinates."""
from collections import Counter
from itertools import chain
import numpy as np
import csv
from spanver.v7_inputs import components
from tools.cross23_meter import OUT,rows,cache,assign,read,dump

def main():
    ds=rows()[:551]
    groups=list(components(ds))
    split=read(OUT/'22-split.json')
    assert sorted(chain.from_iterable(groups))==list(range(551))
    count=10000;seed=23001178
    rng=np.random.default_rng(seed)
    freq=np.zeros((count,len(groups)),np.int16)
    for b in split:
        idx=[j for j,unit in enumerate(groups) if unit[0] in b['t']]
        assert all(set(groups[j]).issubset(b['t']) for j in idx)
        freq[:,idx]=rng.multinomial(len(idx),np.full(len(idx),1./len(idx)),size=count)
    assert np.all(freq.sum(1)==len(groups))
    hist=read(OUT/'23-diagnostic.json')
    def profile(pp):
        G=np.zeros((551,3),np.int32)
        located={};causes=Counter()
        for i,(row,out) in enumerate(zip(ds,pp,strict=True)):
            g=row['spans']
            hits=assign([dict(start=l,end=h) for l,h in out],g)
            located[i]=set(hits)
            G[i]=[len(g),len(out),len(hits)]
            if g:
                if not out:causes['silent']+=len(g)
                elif not hits:causes['off_target']+=len(g)
                else:causes['additional']+=len(g)-len(hits)
        for key,source in hist.items():
            cases=Counter()
            for item in source['rows']:
                i,j=item['i'],item['j']
                cases['matched' if j in located[i] else 'silent' if not pp[i] else 'off_target']+=1
            causes[key]=dict(cases)
        totals=np.stack([G[list(c)].sum(0) for c in groups])
        g,p,t=G.sum(0)
        a,b,c=(freq.astype(float)@totals).T
        return 2*c/(a+b),dict(raw=list(map(int,[t,p-t,g-t])),span=2*t/(g+p),causes=dict(causes))
    out={};ref={}
    def ci(x):return np.quantile(x,[.025,.975]).tolist()
    controls=read(OUT/'23-rotated-coords.json')
    base=cache('23-local-coords')
    for tag in ['t','c']:
        ref[tag],record=profile(base[tag]['safe'])
        out['safe-'+tag]=dict(record,interval=ci(ref[tag]))
    extra,record=profile(controls['baseline'])
    out['rotated_baseline']=dict(record,interval=ci(extra),safe_minus_baseline=ci(ref['c']-extra))
    for name in ('local','focus','consensus','cost','guard','jury','snap'):
        results=cache('23-'+name+'-coords')
        with (OUT/f'23-{name}-scores.csv').open(encoding='utf8') as fp:
            values=list(csv.DictReader(fp))
        names={v['plan'] for v in values if v['preselected']=='1' or v['valid']=='1'}-{'safe','robust'}
        for k in sorted(names):
            for tag in ['t','c']:
                pred=results[tag][k]
                samples,record=profile(pred)
                row=next(v for v in values if v['split']==tag and v['plan']==k)
                assert record['raw']==[int(row[x]) for x in ['TP','FP','FN']]
                out[name+'/'+k+'-'+tag]=dict(record,interval=ci(samples),minus_safe=ci(samples-ref[tag]))
    dump(OUT/'23-uncertainty.json',dict(groups=len(groups),count=count,seed=seed,profiles=out))
    print(len(groups),len(out),flush=True)
if __name__=='__main__':main()
