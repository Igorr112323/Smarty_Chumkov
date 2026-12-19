"""Compare token-aware interval utilities at matched safeguards on validation only."""
import sys
from tools.pivot_lab import freeze,finish,evaluate,best
from tools.pivot_runtime import inputs
from tools.pivot_prepare import cache
from tools.swap_curve import steps
from spanver.pivot_fact import detect
from spanver.pivot_cost import choices,decide
def run(outer):
    tag='t' if outer else 'v'
    m,bags,ref,seq=inputs(tag,False)
    raw=cache('target-'+tag)
    forced=[detect(e.a,m.rows[b[1]]['document_text']) for e,b in zip(seq,bags)]
    allopts=[choices(e,r,f) for e,r,f in zip(seq,raw,forced,strict=True)]
    stream=[(*b,list(map(tuple,f or e.p['base']))) for b,f,e in zip(bags,forced,seq)]
    def apply(cfg):
        return [decide(e,s,f,cfg) for e,s,f in zip(seq,allopts,forced,strict=True)]
    if outer:return finish('cost',m,bags,ref,apply)
    plans={}
    for key in next(s for s in allopts if s):
        decoder,price,source=key.split('-')
        scores=[s[key] if s else None for s in allopts]
        for cut,d in steps(m,stream,scores):
            if not d['valid']:continue
            tags=['overall',price,source,decoder]
            if d['raw'][0]>=ref[0]['raw'][0] and d['raw'][1]<=ref[0]['raw'][1]:
                tags.append('strict')
            if d['token_fpr']<=.25:
                tags+=['limit-'+price,'limit-'+source,'limit-'+decoder]
                if d['token']>=.53:tags.append('guard')
            if d['token_fpr']<=.22:tags.append('careful')
            if d['P']==ref[0]['P']:tags.append('matched')
            best(plans,tags,d,dict(key=key,cut=cut))
    for k,p in plans.items():
        d=evaluate(m,bags,ref,apply(p['cfg']))
        assert d['raw']==p['raw'],k
        p.update(d)
    freeze('cost',ref,plans,'guard' if 'guard' in plans else 'overall')
if __name__=='__main__':run('--final' in sys.argv)
