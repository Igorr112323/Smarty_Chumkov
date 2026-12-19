"""Descriptive paired document bootstrap for fixed OOF predictions. No policy selection."""
import json
from pathlib import Path
import numpy as np
from spanver.v7_inputs import components
from tools.cause_verify import count
from tools.window_data import data
from tools.mass_meter import read,save
from tools.prec_summary import SERIES
ROOT=Path('out')
def main():
    rows=data()[:551]
    groups=components(rows)
    base=read(ROOT/'mass-coords-2.json')
    assert all(len({base[str(i)]['fold'] for i in g})==1 for g in groups)
    sets={'baseline':[base[str(i)]['coords'] for i in range(551)]}
    for p,part in SERIES.items():
        cfgs=read(ROOT/f'prec{part}-coords.json')
        for name in cfgs:
            if p+'/'+name in ('a/precision','a/rerank','b/cheap-0','b/augmented',
                              'f/cost-long','f/cost-both','f/vote-combined'):
                sets[p+'/'+name]=cfgs[name]
    def stats(coords):
        raw=np.asarray([count(r,c)[0][:7] for r,c in zip(rows,coords,strict=True)],dtype=np.int32)
        return np.asarray([raw[g].sum(axis=0) for g in groups],dtype=np.float64)
    blocks=np.stack([stats(pp) for pp in sets.values()],axis=1).reshape(len(groups),-1)
    gen=np.random.default_rng(20261219)
    # Resample lineage components within a fold, use the same draws for all plans.
    total=np.zeros((10000,blocks.shape[1]))
    for k in range(5):
        ix=[j for j,g in enumerate(groups) if base[str(g[0])]['fold']==k]
        size=len(ix)
        weights=gen.multinomial(size,np.full(size,1./size),size=len(total))
        total+=weights@blocks[ix]
    v=total.reshape(len(total),len(sets),7)
    f1=2*v[:,:,0]/(2*v[:,:,0]+v[:,:,1]+v[:,:,2])
    fpr=v[:,:,4]/(v[:,:,4]+v[:,:,6])
    def interval(a):
        return np.quantile(a,[.025,.5,.975]).tolist()
    out=dict(draws=len(v),seed=20261219,components=len(groups),fixed_predictions={})
    for j,name in enumerate(sets):
        out['fixed_predictions'][name]=dict(span=interval(f1[:,j]),token_FPR=interval(fpr[:,j]),
                    delta_vs_baseline=interval(f1[:,j]-f1[:,0]))
    save(ROOT/'20-uncertainty.json',out)
    print(len(groups),out['fixed_predictions']['f/cost-long'])
if __name__=='__main__':
    main()
