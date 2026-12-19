"""One vote per series. Choose the threshold on val using each whole tied block."""
from pathlib import Path
import argparse,numpy as np
from tools.prec_fit import features
from tools.swap_audit import read,load,OUT
from tools.swap_eval import rows,Meter,compare,freeze,check,final,utility,lockfile
from tools.swap_curve import emit,steps,bags_for
from spanver.swap_committee import source_views,consensus,bid
def build(part,bags,samples):
    locks={name:{key:v['cfg'] for key,v in read(lockfile(name))['validation'].items()}
          for name in ('first','guard','transfer','curve','budget')}
    heads=sorted({x['head'] for x in locks['transfer'].values()})
    ix=features('main')['idx']
    cache={}
    for k in range(5):
        for n in heads:
            with np.load(OUT/f'prec-prob-{k}-{n}.npz',allow_pickle=False) as f:
                cache[k,n]=f['score']
    result=[]
    for b,(k,i,z,p,u,v,cut,f,a) in zip(bags,load(part),strict=True):
        assert b[:2]==(k,i)
        p.update({n:cache[k,n][ix==i].tolist() for n in heads})
        assert all(all(0<=x<=1 for x in p[n]) for n in heads)
        views=source_views(samples[i]['model_output'],z,p,u,v,cut,heads)
        assert views['long'][1]==b[5]
        result.append(consensus(locks,k,z,views))
    return result
def run(outer):
    tag='t' if outer else 'v'
    meter=Meter(rows())
    bags=bags_for(meter,tag)
    opinions=build(tag,bags,meter.rows)
    def apply(cfg):
        scores=[bid(s,cfg['mode'],cfg['price']) for s in opinions]
        return emit(bags,scores,cfg['cut'])
    if outer:
        return final('committee',bags,meter,apply)
    base=check('v',bags,meter,'f')
    best={};sizes={}
    for mode in ('plain','veto','stack','risk','robust','confirm'):
        sizes[mode]=0
        for price in (0.,.035,.075,.11,.16,.23,.32):
            for t,m in steps(meter,bags,[bid(s,mode,price) for s in opinions]):
                sizes[mode]+=1
                if not m['valid']:
                    continue
                cfg=dict(mode=mode,price=price,cut=t)
                keys=[mode,'overall']
                if m['raw'][0]>base[0]['raw'][0] and m['raw'][1]<=base[0]['raw'][1]:
                    keys.extend(['strict','strict-'+mode])
                if m['token_fpr']<=.24:
                    keys.append('stable')
                for n in keys:
                    if n not in best or utility(m)>utility(best[n]):
                        best[n]=dict(m,cfg=cfg)
    for name,b in best.items():
        m,h=meter.measure(bags,apply(b['cfg']))
        assert m['raw']==b['raw']
        best[name]=dict(compare(m,h,base),cfg=b['cfg'])
    print(sizes)
    freeze('committee',base,best,'overall',list(best.items()))
if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--final',action='store_true')
    run(p.parse_args().final)
