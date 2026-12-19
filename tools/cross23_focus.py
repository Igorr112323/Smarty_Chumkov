"""Use a full non-target model to distinguish broad and local labels on every fold."""
import sys,numpy as np
from tools.cross23_meter import data,cache,storelock,measure,read,OUT,store
from tools.swap_eval import summarize
from spanver.cross23_focus import classify,emit
def collect(tag,m,bags):
    stats=cache('cond23')
    heads=cache('post23-'+tag)
    if tag=='c':heads['full']=cache('post23-full-c')
    out={}
    for name in ('plain','all','full'):
        seq=[]
        for j,(k,i,p) in enumerate(bags):
            fold=k if tag!='c' else (k+1)%5
            seq.append(classify(m.rows[i]['model_output'],p,heads[name][j],stats[str((fold,i))]))
        out[name]=seq
    return out
def predict(records,cfg):
    return [emit(z,cfg) for z in records[cfg['source']]]
def producer(tag,m,bags):
    records=collect(tag,m,bags)
    store('focus23-'+tag,records)
    return lambda cfg:predict(records,cfg)

def valid():
    m,bags=data('v');plans={};records=collect('v',m,bags)
    store('focus23-v',records)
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
    for source,seq in records.items():
        for key in ('dual','partial','hard','clause','bayes'):
            baseline=plans['reserve' if 'reserve' in plans else 'overall']['cfg']
            par=dict(baseline,source=source,edge=key)
            plans['compare-'+source+'-'+key]=dict(cfg=par,val=m.measure(bags,predict(records,par))[0])
    for key,p in plans.items():
        observed=m.measure(bags,predict(records,p['cfg']),True)[0]
        assert observed['raw']==p['val']['raw'],key
        p['val']=observed
    storelock('focus',plans,'reserve' if 'reserve' in plans else 'overall')
if __name__=='__main__':
    if '--final' in sys.argv:measure('focus',producer)
    else:valid()
