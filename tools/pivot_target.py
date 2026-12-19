"""Match-first supervised decoder. Lock settings before outer scoring."""
import sys
from tools.pivot_lab import freeze,finish,evaluate,best,metric
from tools.pivot_runtime import inputs
from tools.pivot_prepare import cache
from tools.swap_curve import steps
from spanver.pivot_fact import detect
from spanver.pivot_target import proposals,output
def run(outer):
    tag='t' if outer else 'v'
    m,bags,ref,seq=inputs(tag,False)
    raw=cache('target-'+tag)
    forced=[detect(e.a,m.rows[b[1]]['document_text']) for e,b in zip(seq,bags)]
    allopts=[proposals(e,r,f) for e,r,f in zip(seq,raw,forced,strict=True)]
    stream=[(*b,list(map(tuple,f or e.p['base']))) for b,f,e in zip(bags,forced,seq)]
    def apply(cfg):
        return [output(e,r,f,cfg) for e,r,f in zip(seq,raw,forced,strict=True)]
    if outer:return finish('target',m,bags,ref,apply)
    plans={}
    for key in next(s for s in allopts if s):
        a,b,c=key.split('-')
        scores=[(s[key][0],tuple(s[key][1])) if s else None for s in allopts]
        for cut,d in steps(m,stream,scores):
            if not d['valid']:continue
            keys=['overall',a,b,c]
            if d['raw'][0]>=ref[0]['raw'][0] and d['raw'][1]<=ref[0]['raw'][1]:keys.append('strict')
            if d['token']>=.535 and d['token_fpr']<=.27:keys.append('reserve')
            best(plans,keys,d,dict(key=key,cut=cut))
        if c=='solo' and b!='original':
            cfg=dict(key=key,fixed_count=True)
            d=evaluate(m,bags,ref,apply(cfg))
            plans['fixed-'+a+'-'+b]=dict(d,cfg=cfg)
        if a=='hit' and b=='native':
            cfg=dict(key=key,cut=0.)
            plans['native-'+c]=dict(evaluate(m,bags,ref,apply(cfg)),cfg=cfg)
    for k,p in plans.items():
        d=evaluate(m,bags,ref,apply(p['cfg']))
        assert d['raw']==p['raw'],k
        p.update(d)
    freeze('target',ref,plans,'overall')
if __name__=='__main__':run('--final' in sys.argv)
