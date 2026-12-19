"""No tuning. Recompute the series 25 baseline and score each locked veto twice."""
import argparse,json,hashlib
from functools import lru_cache
from pathlib import Path
import numpy as np
from tools.veto28_select import LOCK,material,apply,rows,cache,read,dump,OUT,Meter,fingerprint
from tools.steady24_measure import FIELDS,counts,evaluate_one,components
from tools.pivot_prepare import store

def audit(ds,baseline,chosen,rows_in,pp):
    groups=components(ds[:551])
    folds={i:k for k,i,u,z in rows_in}
    assert sorted(folds)==list(range(551)) and len(rows_in)==551 and len(groups)==533
    assert all(len({folds[j] for j in g})==1 for g in groups)
    for j,p in enumerate(pp):
        assert not p or p==baseline[j]
    assert chosen['raw'][0]+chosen['raw'][2]==213

def run(lock,targets,do_replay=False):
    ds=rows();meter=Meter(ds);split=read(OUT/'22-split.json')
    @lru_cache(None)
    def independent(i,edges):
        a=ds[i]['model_output']
        assert len(set(edges))==len(edges) and all(0<=l<=h<len(a) for l,h in edges)
        assert all(y<b for (_,y),(b,_) in zip(sorted(edges),sorted(edges)[1:]))
        p=[dict(start=l,end=h) for l,h in edges]
        extra,outside,_=evaluate_one(ds[i],p)
        return np.array(counts(ds[i],p)+extra.tolist()+[outside],int)
    history=read(OUT/'25-scores.json')
    original=read(OUT/'25-coords.json')
    paired={};coordinates={};post=[]
    plans={'baseline':None,**lock['plans']}
    if targets is not None:plans={n:plans[n] for n in ['baseline',targets] if n in plans}
    for tag in ('t','c'):
        bags,pred,scores=material(ds,tag,lock['prior'])
        assert all(i in split[k][tag] and i in split[u]['t'] for k,i,u,z in bags)
        assert [[list(y) for y in p] for i,p in sorted((b[1],v) for b,v in zip(bags,pred))]==original[tag]
        paired[tag]={};coordinates[tag]={}
        for name,cfg in plans.items():
            new=[apply(p,s,cfg) for p,s in zip(pred,scores,strict=True)]
            sta,hits=meter.measure(bags,new,True)
            audit(ds,pred,sta,bags,new)
            matrix=np.zeros((5,len(FIELDS)),int);order=[None]*551
            clean=0;muted=0;blocked_positive=0
            for (k,i,u,z),p,q in zip(bags,pred,new,strict=True):
                edges=tuple(map(tuple,q));order[i]=[list(t) for t in edges]
                matrix[k]+=independent(i,edges)
                if not ds[i]['spans']:clean+=len(q)
                if p and not q:
                    muted+=1;blocked_positive+=int(bool(ds[i]['spans']))
                    assert not z['force']
            assert matrix.tolist()==sta['folds'] and matrix.sum(0).tolist()==sta['raw']
            if cfg is None:
                assert history[tag]['raw']==sta['raw'] and history[tag]['folds']==sta['folds']
                base=sta['raw'];fp0=clean;matches=hits
            assert hits<=matches
            x=sta['raw'];delta=fp0-clean
            sta.update(clean_fp=clean,removed_clean=delta,lost=base[0]-x[0],fp_location=x[1]-clean,
                muted=muted,blocked_positive=blocked_positive,removed_token_fp=base[4]-x[4],
                lost_token_tp=base[3]-x[3],qualified=bool(sta['valid'] and sta['span']>=.5))
            paired[tag][name]=sta;coordinates[tag][name]=order
            if name in ['baseline',lock['chosen']] or name.endswith('-limited'):
                print(tag,name,x[:3],clean,round(sta['span'],5),round(sta['token'],5),round(sta['token_fpr'],5),flush=True)
    return paired,coordinates
def main():
    if not __debug__:raise RuntimeError('Assertions required')
    parser=argparse.ArgumentParser()
    parser.add_argument('mode',choices=['score','replay','final'])
    args=parser.parse_args()
    lock=read(LOCK)
    assert all(fingerprint(k)==v for k,v in lock['inputs'].items())
    results=OUT/'28-scores.json'
    if args.mode=='score' and results.exists():raise FileExistsError('Use replay')
    winner=lock['chosen']
    if args.mode=='final':
        old=read(results)
        if not all(old['results'][t][winner]['qualified'] for t in ['t','c']):raise ValueError('No release')
        if (OUT/'28-final.json').exists():raise FileExistsError('Already finalized')
    ab,xy=run(lock,winner if args.mode=='final' else None)
    stats=dict(lock=fingerprint(LOCK),fields=FIELDS,chosen=winner,results=ab)
    if args.mode=='score':
        store('28-coords',xy)
        dump(OUT/'28-matrix.json',dict(chosen=winner,t=ab['t'][winner],c=ab['c'][winner]))
        dump(OUT/'28-chosen-coords.json',{t:xy[t][winner] for t in xy})
        dump(results,stats)
    else:
        orig=read(results);coords=cache('28-coords')
        assert orig['lock']==stats['lock'] and orig['chosen']==winner
        for t in ab:
            for n,v in ab[t].items():
                assert v==orig['results'][t][n] and xy[t][n]==coords[t][n]
        print('All coordinates and count cells identical',flush=True)
        if args.mode=='final':dump(OUT/'28-final.json',stats)
if __name__=='__main__':main()
