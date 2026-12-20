"""Transfer diagnostics for learned representations; development only.

Calibrate each *single-channel* decision on the two validation halves or
their union. Use no source id to score a novel answer. All development
statistics, including AUC pair counts, are exported before any formal trial.
"""
import argparse,json,time
from collections import defaultdict
from tools.scoreboard38 import *
from tools.encode38 import load
from tools.portable38 import FEATURES
from tools.fit38 import targets
from tools.diagnostics38 import description
from tools.channels38 import Sweep,subset
from spanver.fact38 import checksum
from spanver.grounds38 import within

def masks(m,x,y):
    n=np.bincount(m['I'])
    explicit=(x[:,1]>.5)&(x[:,2]>.89)&(n>1)
    return {'any':(x[:,0]>.5,None),'broad':(x[:,1]>.5,None),
        'hit':(y[:,0]>.5,~explicit[m['I']]),'covered':(y[:,4]>.5,~explicit[m['I']])}

def comparison(m,x,y,a,b,rows):
    out={}
    traits=masks(m,x,y)
    dom=np.array([r['domain']for r in rows])
    for key,values in [('any',a[:,0]),('broad',a[:,1]),('hit',b[:,0]),('covered',b[:,4])]:
        positive,mask=traits[key]
        names=['pooled']+sorted(k for k in set(dom)if sum(dom==k)>=10)
        stats={}
        for name in names:
            ids=dom==name if name!='pooled'else np.ones(len(rows),dtype=bool)
            if mask is not None:ids=ids[m['I']]&mask
            stats[name]=description(values[ids],positive[ids])
        out[key]=stats
    return out

def fields(m,a,b):
    risk=.55*b[:,0]+.24*b[:,1]+.21*b[:,4]
    maximum=within(risk,m['I'])
    return dict(response=(a[:,0],False),broad=(.68*a[:,1]+.32*a[:,2],False),
        joined=(.42*a[:,0]+.28*a[:,1]+.30*maximum,False),
        local=(risk,True),present=(b[:,4],True))

def boxes(m,channel,cut):
    v,unit=channel
    selected=[[]for _ in m['F']]
    where=m['I']if unit else np.arange(len(selected))
    table=m['B']if unit else m['F']
    for j in np.where(v>=cut)[0]:selected[where[j]].append(tuple(map(int,table[j])))
    return selected

def optimize(m,validation,halves,cues):
    policy={}
    sw=Sweep(validation)
    grid=np.arange(.05,.88,.02).round(4)
    for key,cue in cues.items():
        counts=np.stack([sw.at(boxes(m,cue,t))for t in grid])
        out={}
        for name,ids in zip('TCM',[*halves,np.arange(len(validation))]):
            raw=counts[:,ids].sum(1)
            s,t,a,u,v,w=rates(raw).T
            utility=s+.25*t+.13*a-2.5*(np.maximum(0,u-.36)+np.maximum(0,v-.36)+np.maximum(0,w-.36))
            score=.6*utility+.2*np.r_[utility[0],utility[:-1]]+.2*np.r_[utility[1:],utility[-1]]
            k=int(np.argmax(score))
            out[name]=dict(cut=float(grid[k]),validation=totals(counts[k].sum(0)),fitness=float(score[k]))
        policy[key]=out
    return policy

def evaluate(tag,models):
    r,v,f,h=data()
    m=load('gold',['top-224n'],r+v)
    tr=subset(m,np.arange(len(r)))
    dev=subset(m,np.arange(len(r),len(r)+len(v)))
    x,y=targets(r,tr)
    out={}
    start=time.monotonic()
    for name in models:
        record=json.loads((REPORT/('export-'+name+'.json')).read_bytes())
        path=FEATURES/(name+'.npz')
        assert checksum(path)==record['archive']
        with np.load(path)as z:
            val=fields(dev,z['standard_head'][len(r):],z['standard_unit'][len(tr['I']):])
            opt=optimize(dev,v,h,val)
            row=dict(calibration=opt,model_sha=record['model'])
            for k,config in opt.items():
                proof=report(v,boxes(dev,val[k],config['M']['cut']),domains=False)['total']
                assert config['M']['validation']==proof
            for section in ('standard','domain'):
                a=z[section+'_head'][:len(r)]
                b=z[section+'_unit'][:len(tr['I'])]
                assert np.isfinite(a).all()and np.isfinite(b).all()
                q=fields(tr,a,b)
                obj=row[section]=dict(auc=comparison(tr,x,y,a,b,r),quality={})
                for key,params in opt.items():
                    visible={}
                    for k,record2 in params.items():
                        if section=='domain' and k!='M':continue
                        box=boxes(tr,q[key],record2['cut'])
                        visible[k]=report(r,box,f if section=='standard'else None,check=(k=='M'))
                    obj['quality'][key]=visible
        out[name]=row
        t=row['domain']
        print(name,[round(t['auc'][s]['pooled']['auc'],4)for s in ('any','broad','hit','covered')],
            concise(t['quality']['joined']['M']['total']),round(time.monotonic()-start,1),flush=True)
    target=REPORT/('probe-study-'+tag+'.json')
    export(target,dict(tag=tag,results=out,script=checksum(__file__),order='T and C use one val half, M uses both. No learning outside development.',
        AUC='(2*ordered+tied)/(2*positive*negative), excluding uninformative multiunit whole-answer assignments for local AUC'))
if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('tag')
    p.add_argument('models',nargs='+')
    evaluate(**vars(p.parse_args()))
