"""Compare fixed evidence retrieval choices on development. No new fits.
One marker statement router is kept identical in every arm, including thresholds.
"""
import json,argparse
import numpy as np
from tools.encode38 import load
from tools.extract38 import inputs
from tools.scoreboard38 import data,REPORT,concise,report,export
from tools.guardvec38 import read as guard
from tools.facts38 import expand
from tools.diagnostics38 import description
from tools.fit38 import targets
from spanver.fact38 import checksum
from spanver.grounds38 import scores
from spanver.support38 import attach
from spanver.mixed38 import infer

def change(base,mode):
    m=dict(base)
    for kind,key in [('X','names'),('U','unit_names')]:
        table=base[kind].copy()
        cols=list(base[key])
        index=cols.index('top_ent')
        alt=cols.index('context_ent')
        if mode=='standard':coef=0.
        elif mode=='second':coef=1.
        elif mode=='corroborated':coef=.5
        elif mode=='more_support':coef=(table[:,alt]>table[:,index]).astype(float)
        elif mode=='strongest_conflict':
            coef=(table[:,cols.index('context_contra')]>table[:,cols.index('top_contra')]).astype(float)
        elif mode=='different_local':coef=float(kind=='U')
        elif mode=='different_global':coef=float(kind=='X')
        elif mode=='qualified':
            # Use the longer window for unresolved, weakly contradictory cases.
            disp=np.clip(table[:,cols.index('top_neutral')]*1.3,0,.9)
            coef=disp*np.where(table[:,alt]>table[:,index],1.,.5)
        else:raise ValueError(mode)
        for suffix in ('neutral','ent','contra','diff','margin','conflict','entropy'):
            i,j=cols.index('top_'+suffix),cols.index('context_'+suffix)
            table[:,i]=(1.-coef)*table[:,i]+coef*table[:,j]
        m[kind]=table
    return m


def compare(groups,limit):
    tr,v,f,h=data()
    trial=REPORT/'mixed-a-selection.json'
    reference=json.loads(trial.read_bytes())
    fixed=reference['options']['general-marked']['params']['M']
    assert reference['readouts']in (None,{}) or fixed['response']['gate']=='soft'and fixed['units']['score']=='hybrid'
    record=dict(script=checksum(__file__),base=checksum(trial),policy=fixed,source='development only, no models fitted',
        budget=limit,results={})
    for group in groups:
        rows=inputs(group)
        base=load(group,['top-224n','context-224n'+str(limit)],rows)
        pred=guard(group,rows=rows)
        label,units=targets(rows,base)
        dom=np.array([x['domain']for x in rows])
        only=np.arange(len(rows))<len(tr)
        where=base['I']
        nonambiguous=~((label[:,1]>.5)&(label[:,2]>.86)&(np.bincount(where)>1))
        for mode in ('standard','second','corroborated','more_support','strongest_conflict','different_local','different_global','qualified'):
            m=change(base,mode)
            z=scores(m)
            attach(z,m,pred)
            for q,e in zip(z,expand(group,rows,m,z)):
                e['raw_nli']=e.pop('nli')
                q.update(e)
            b=infer(m,z,fixed)
            out=record['results'].setdefault(mode,{})
            if group=='gold':
                out['train']=report(tr,b[:len(tr)],f)
                out['val']=report(v,b[len(tr):])
                out['auc']={}
                for domain in ('sberquad','ruscibench'):
                    k=(dom==domain)&only
                    use=k[where]&nonambiguous[where]
                    out['auc'][domain]={}
                    for key in ('semantic','contradiction','hybrid','asserted_fact'):
                        out['auc'][domain][key]=dict(global_response=description(z[0][key][k],label[k,0]>.5),
                            local=description(z[1][key][use],units[use,0]>.5))
                print(group,mode,concise(out['train']['total']),round(out['val']['total']['span']['f1'],4),flush=True)
            else:
                out[group]=report(rows,b,domains=False)
                print(group,mode,concise(out[group]['total']),flush=True)
    print('baseline and alternatives',export(REPORT/('window-'+str(limit)+'.json'),record))

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--groups',nargs='+',default=['gold','authored'])
    p.add_argument('--limit',type=int,default=420)
    compare(**vars(p.parse_args()))
