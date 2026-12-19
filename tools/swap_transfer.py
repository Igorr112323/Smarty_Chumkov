"""New source ablations with matched threshold, head, and prior. Every pair stays in its fold."""
from pathlib import Path
import json,argparse
import numpy as np
from tools.swap_eval import Meter,rows,inputs,compare,utility,freeze,check,final,lockfile
from tools.swap_audit import load,OUT,read
from tools.prec_fit import features
from tools.claim_fit import folds
from tools.window_data import data
from spanver.swap_policy import table,endpoint,options,details
from spanver.swap_guard import select,decorate

def make(bags,part,samples):
    ix=features('main')
    configs=read(lockfile('guard'))['validation']
    layouts={'base':None,'same':configs['same_count']['cfg'],'return':configs['positive_only']['cfg']}
    frozen=load(part)
    refs=list(folds(data()))
    for tag in ('long','feedback','science','muserc','danetqa','new4'):
        cache={}
        for k,a,c,t,aux in refs:
            with np.load(OUT/f'prec-prob-{k}-{tag}.npz',allow_pickle=False) as u:
                assert all(u[m].tolist()==j for m,j in [('fit',a),('cal',c),('outer',t),('aux',aux)])
                cache[k]=u['score']
        result={n:[] for n in layouts}
        for base,(k,i,z,p,u,v,cut,f,a) in zip(bags,frozen,strict=True):
            assert (k,i)==base[:2]
            vals=cache[k][ix['idx']==i].tolist()
            assert all(0<=s<=1 for s in vals)
            if tag=='long':
                assert vals==p['long']
            p['long']=vals
            cells=decorate(samples[i]['model_output'],details(z,table(z,p,u,v,cut)))
            orig=endpoint(z,cells,0)
            opts=options(z,cells,orig)
            for label,cfg in layouts.items():
                result[label].append(select(cells,opts,orig,cfg) if cfg else orig)
        for prefix,outputs in result.items():
            yield prefix+'-'+tag,dict(head=tag,rule=layouts[prefix],key=prefix+'-'+tag),outputs

def run(outer):
    sample=rows()
    part='t' if outer else 'v'
    bags=list(inputs(part))
    meter=Meter(sample)
    base=check(part,bags,meter,'f')
    modes={}
    evaluations={}
    for key,cfg,pred in make(bags,part,sample):
        if outer:
            modes[key]=pred
            continue
        m,h=meter.measure(bags,pred)
        if key=='base-long':
            assert m['raw']==base[0]['raw']
        evaluations[key]=dict(compare(m,h,base),cfg=cfg)
    if outer:
        return final('transfer',bags,meter,lambda cfg:modes[cfg['key']])
    candidates=[n for n,v in evaluations.items() if v['valid'] and v['step']]
    winner=max(candidates,key=lambda n:utility(evaluations[n])) if candidates else 'base-long'
    freeze('transfer',base,evaluations,winner,list(evaluations.items()))
if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--final',action='store_true')
    run(p.parse_args().final)
