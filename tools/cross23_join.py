"""Pair disjoint A models with the same target. Search only on out/data/val."""
import sys,numpy as np
from tools.cross23_meter import data,cache,storelock,measure,read,OUT,store
from tools.swap_eval import summarize
from spanver.cross23_join import build,emit

def collect(tag,m,bags):
    # The rotated fold k-1 predicts the same documents as the historical fold k.
    split=read(OUT/'22-split.json')
    for k,x in enumerate(split):
        other=split[(k-1)%5]
        assert x['t']==other['c'] and set(x['t']).isdisjoint(other['train']+other['t']+x['train']+x['c'])
    mirror={'v':'mirror','t':'c','c':'t'}[tag]
    alt=cache('cross23-'+mirror)
    raw=cache('post23-'+tag)
    other=raw if tag=='v' else cache('post23-'+mirror)
    index={(k,i):j for j,(k,i,_) in enumerate(alt)}
    result={}
    for name in ('plain','all'):
        seq=[]
        for j,(k,i,p) in enumerate(bags):
            kk=(k+(1 if tag=='c' else -1))%5
            z=index[kk,i]
            seq.append(build(m.rows[i]['model_output'],p,raw[name][j],alt[z][2],other[name][z]))
        result[name]=seq
    return result

def predict(records,cfg):
    return [emit(z,cfg) for z in records[cfg['source']]]
def producer(tag,m,bags):
    records=collect(tag,m,bags)
    store('join23-'+tag,records)
    return lambda cfg:predict(records,cfg)

def valid():
    m,bags=data('v');plans={};records=collect('v',m,bags)
    store('join23-v',records)
    def add(keys,d,cfg):
        def quality(x):return (x['span'],-x['raw'][1],x['token']-x['token_fpr'])
        for k in keys:
            if k not in plans or quality(d)>quality(plans[k]['val']):
                plans[k]=dict(cfg=cfg,val=d)
    for name,items in records.items():
        def cost(j,coords):return m.one(bags[j][1],tuple(map(tuple,coords)))[0]
        rest=np.array([cost(j,x['force'] or []) for j,x in enumerate(items)])
        init=rest.sum(axis=0)
        prototype=next(x for x in items if not x['force'])
        ratings={k:np.array([z['ratings'][k] if not z['force'] else -np.inf for z in items]) for k in prototype['ratings']}
        order={k:np.argsort(-v,kind='stable') for k,v in ratings.items()}
        for key in prototype['edges']:
            new=np.array([cost(j,x['force'] or [x['edges'][key]]) for j,x in enumerate(items)])
            for signal,ix in order.items():
                vals=ratings[signal][ix]
                ties=(np.r_[vals[1:],-np.inf]!=vals)&np.isfinite(vals)
                raw=init+np.cumsum((new-rest)[ix],axis=0)
                tp,fp,fn,t,u,v,w,a,b,c,d,e,f,g,h,out=raw.T
                ok=ties&(2*t>=u+v)&(u<=.35*(u+w))&(2*a>=b+c)&(b<=.4*(b+d))&(f<=.4*(f+h))
                span=2*tp/(2*tp+fp+fn)
                reserve=(u<=.26*(u+w))&(2*t>=.52*(2*t+u+v))
                for tags,mask in [(['overall','source-'+name,'edge-'+key,'ranking-'+signal],ok),
                                  (['reserve','reserve-'+name],ok&reserve),
                                  (['matched'],ok&(tp+fp==265)),(['noextra'],ok&(fp<=150))]:
                    if not mask.any():continue
                    j=int(np.argmax(np.where(mask,span,-1)))
                    y=summarize(raw[j]);assert y['valid']
                    add(tags,y,dict(source=name,edge=key,signal=signal,cut=float(vals[j])))
        print(name,len(plans),flush=True)
    for key,p in plans.items():
        observed=m.measure(bags,predict(records,p['cfg']),True)[0]
        assert observed['raw']==p['val']['raw'],key
        p['val']=observed
    storelock('join',plans,'reserve' if 'reserve' in plans else 'overall')
if __name__=='__main__':
    if '--final' in sys.argv:measure('join',producer)
    else:valid()
