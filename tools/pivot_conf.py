"""Val-only study of confidence-based width, then score reranking on those widths."""
from tools.pivot_lab import freeze,finish,evaluate,best,metric,path,read
from tools.pivot_runtime import inputs
from tools.pivot_prepare import cache
from tools.swap_curve import steps
from spanver.pivot_fact import detect
from spanver.pivot_trim import prepare
from spanver.pivot_conf import measures,decision,resize
import sys
def run(outer):
    tag='t' if outer else 'v'
    m,bags,ref,seq=inputs(tag,True,('target','cost'))
    raw=cache('target-'+tag)
    forced=[detect(e.a,m.rows[b[1]]['document_text']) for e,b in zip(seq,bags)]
    src=[prepare(e,r,f) for e,r,f in zip(seq,raw,forced,strict=True)]
    saved={}
    def signals(name):
        if name not in saved:saved[name]=[measures(e,s,r,name) for e,s,r in zip(seq,src,raw)]
        return saved[name]
    def apply(cfg):
        return [decision(e,s,r,f,cfg) for e,s,r,f in zip(seq,src,signals(cfg['parent']),forced)]
    if outer:return finish('conf',m,bags,ref,apply)
    plans={}
    for family in ['cost/'+k for k in ('hit','fee','balanced','pure','wide','clean')]+['target/'+k for k in ('overall','hit','native','proof')]:
        group,key=family.split('/')
        prev=read(path(group))['plans'][key]
        label=family.replace('/','-')
        for mode in ('near','phrase','peak'):
            for kind in ('score','mass','broad','context','joint'):
                for scale in (.2,.3,.4,.5,.65,.85):
                    cfg=dict(parent=family,signal=kind,mode=mode,penalty=scale)
                    d=evaluate(m,bags,ref,apply(cfg))
                    assert d['P']==prev['P']
                    if not d['valid']:continue
                    keys=['resize',label,kind]
                    if d['token_fpr']<=.25:keys+=['guard','guard-'+label]
                    if d['token_fpr']<=prev['token_fpr']*.85:keys+=['save','save-'+label]
                    if d['raw'][0]>=prev['raw'][0] and d['token']>=.51:
                        low='low-'+label
                        if low not in plans or d['token_fpr']<plans[low]['token_fpr']:
                            plans[low]=dict(d,cfg=cfg)
                    best(plans,keys,d,cfg)
    stream=[(*b,list(map(tuple,f or e.p['base']))) for b,e,f in zip(bags,seq,forced)]
    for short,v in list(plans.items()):
        if not short.startswith(('guard-','low-','save-')):continue
        orig=v['cfg']
        rs=signals(orig['parent'])
        spans=[tuple(resize(e,s,r,orig)) if r else None for e,s,r in zip(seq,src,rs)]
        for evidence in ('context','mass','broad','joint'):
            for factor in (-.20,.15,.35):
                scores=[(r[1]+factor*(r[2][evidence]-.35),lr) if r and not f else None for r,lr,f in zip(rs,spans,forced)]
                for cut,d in steps(m,stream,scores):
                    if not d['valid']:continue
                    tags=['rank','rank-'+evidence]
                    if d['token_fpr']<=.25:tags.append('safe-rank')
                    if d['raw'][1]<=ref[0]['raw'][1]:tags.append('fixed-fp')
                    if d['P']==v['P']:tags.append('equal')
                    best(plans,tags,d,dict(orig,cut=cut,evidence=evidence,factor=factor))
    for k,p in plans.items():
        d=evaluate(m,bags,ref,apply(p['cfg']))
        assert d['raw']==p['raw'],k
        p.update(d)
    freeze('conf',ref,plans,'guard' if 'guard' in plans else 'save' if 'save' in plans else 'resize')
if __name__=='__main__':run('--final' in sys.argv)
