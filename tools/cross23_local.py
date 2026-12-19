"""Matched ablations for localization, silent answers and data sources. Val only for search."""
import sys
from tools.cross23_meter import cache,data,storelock,measure
from tools.swap_curve import steps
from spanver.cross23_policy import decide,analyze,rating,edge

def signals(tag,m,bags):
    posts=cache('post23-'+tag)
    if tag=='c':posts['full']=cache('post23-full-c')
    return {name:[analyze(m.rows[i]['model_output'],p,q) for (k,i,p),q in zip(bags,seq,strict=True)] for name,seq in posts.items()}
def decoder(features,bags):
    return lambda cfg:[decide(p,r,cfg) for (_,_,p),r in zip(bags,features[cfg['source']],strict=True)]
def produce(tag,m,bags):return decoder(signals(tag,m,bags),bags)
def valid():
    m,bags=data('v');features=signals('v',m,bags);apply=decoder(features,bags)
    plans={}
    def add(keys,cfg,y):
        if not y['valid']:return
        for k in keys:
            def quality(v):return (v['span'],-v['raw'][1],v['token']-v['token_fpr'])
            if k not in plans or quality(y)>quality(plans[k]['val']):plans[k]=dict(cfg=cfg,val=y)
    def include(k,cfg):
        plans[k]=dict(cfg=cfg,val=m.measure(bags,apply(cfg))[0])
    for signal in ('fixed','mixed'):
        for source in features:
            cfg=dict(source=source,method='two',adv=.10,signal=signal,threshold=0.)
            include(signal+'-'+source,cfg)
    for source,rr in features.items():
        for method in ('none','mass','posterior','short','two','three'):
            for adv in ([0.] if method=='none' else [-.05,.0,.10,.20,.35]):
                cfg=dict(source=source,method=method,adv=adv,signal='fixed')
                result=m.measure(bags,apply(cfg))[0]
                add(['width','width-'+source,'type-'+method],cfg,result)
        print('span',source,flush=True)
    for source,rr in features.items():
        fixed=plans['width-'+source]['cfg']
        for method,adv in setlist([('none',0.),(fixed['method'],fixed['adv']),('mass',0.),('two',.1)]):
            lr=[tuple(edge(r,method,adv)) for r in rr]
            baseline=[(*b,None,None,list(map(tuple,b[2]['forced'] or ([interval] if b[2]['safe'] else [])))) for b,interval in zip(bags,lr)]
            for key in (*rr[0]['logits'].keys(),'plus-independent','plus-joint','plus-mixed'):
                points=[rating(p,r,key) for (_,_,p),r in zip(bags,rr)]
                stream=[None if q is None else (q,loc) for q,loc in zip(points,lr)]
                for cut,y in steps(m,baseline,stream):
                    if not y['valid']:continue
                    cfg=dict(source=source,method=method,adv=adv,signal=key,threshold=cut)
                    labels=['overall','data-'+source,'signal-'+key]
                    if y['token_fpr']<=.26 and y['token']>=.525:
                        labels.extend(['reserve','reserve-'+source])
                    if y['P']<=265:labels.append('budget')
                    if y['raw'][1]<=150:labels.append('fp')
                    if key.startswith('plus-'):labels.append('more')
                    if key=='independent':labels.append('fresh')
                    add(labels,cfg,y)
        print('decision',source,flush=True)
    for key in ('overall','reserve'):
        orig=plans.get(key)
        if orig:
            for name in features:include('matched-'+key+'-'+name,dict(orig['cfg'],source=name))
    for k,v in plans.items():
        val=m.measure(bags,apply(v['cfg']),True)[0]
        assert val['raw']==v['val']['raw'],k
        v['val']=val
    storelock('local',plans,'reserve' if 'reserve' in plans else 'overall')
def setlist(seq):return list(dict.fromkeys(seq))
if __name__=='__main__':
    if '--final' in sys.argv:measure('local',produce)
    else:valid()
