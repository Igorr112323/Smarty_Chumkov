"""Choose the robust consensus on validation only, before reading outer metrics."""
from tools.pivot_lab import freeze,finish,evaluate,best,metric
from tools.pivot_runtime import inputs
from tools.pivot_prepare import cache
from spanver.pivot_fact import detect
from spanver.pivot_pool import panels,summaries,vote
from tools.swap_eval import summarize
import sys
def run(outer):
    tag='t' if outer else 'v'
    m,bags,ref,seq=inputs(tag,True,('target','cost','conf','syntax'))
    rows=cache('target-'+tag)
    forced=[detect(e.a,m.rows[b[1]]['document_text']) for e,b in zip(seq,bags)]
    views=[panels(e,r,f) for e,r,f in zip(seq,rows,forced,strict=True)]
    def apply(cfg):return [vote(v,f,cfg) for v,f in zip(views,forced)]
    if outer:return finish('pool',m,bags,ref,apply)
    plans={};robust=None
    for g in [('best-',),('safe-',),('clause-',),('panel-',),('safe-','panel-'),('clause-','best-','safe-','panel-')]:
        for method in ['quantile','vote','cover']:
            for q in ([.5] if method=='vote' else [.25,.5,.75]):
                rule=dict(groups=list(g),geometry=method,q=q)
                stats=[summaries(v,rule) for v in views]
                for minvote in (.25,.4,.5,.6,.75,.9,1.):
                    cfg=dict(rule,minvote=minvote)
                    output=[f or ([lr] if lr and score>=minvote-1.e-10 else []) for f,(score,lr) in zip(forced,stats)]
                    d=evaluate(m,bags,ref,output,True)
                    if not d['valid']:continue
                    keys=['overall',method,'+'.join(a[:-1] for a in g)]
                    if d['raw'][1]<=ref[0]['raw'][1]:keys.append('no-fp')
                    if d['token']>=.515 and d['token_fpr']<=.27:
                        keys.append('reserve')
                        folds=[summarize(v) for v in d['folds']]
                        obj=(min(v['span'] for v in folds),d['span'],d['token']-d['token_fpr'])
                        if robust is None or obj>robust:
                            robust=obj
                            plans['robust']=dict(d,cfg=cfg)
                    best(plans,keys,d,cfg)
    for k,p in plans.items():
        assert metric(m,bags,apply(p['cfg']))[0]['raw']==p['raw']
    freeze('pool',ref,plans,'robust' if robust else 'overall')
if __name__=='__main__':run('--final' in sys.argv)
