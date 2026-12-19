"""Predeclared fractions plus val choice. Never sweep the fractions on outer scores."""
import sys
from tools.pivot_runtime import inputs
from tools.pivot_lab import pair,view,finish,evaluate,best,freeze,read,path,OUT,metric
from spanver.pivot_retain import candidates,shrink,predict
from spanver.pivot_fact import detect
from spanver.pivot_blend import apply
def run(outer):
    m,bags,ref,seq=inputs('t' if outer else 'v',True,('blend',))
    slots=[detect(e.a,m.rows[b[1]]['document_text']) for b,e in zip(bags,seq)]
    def proposals(cfg):
        return [predict(e,cfg,slot) for e,slot in zip(seq,slots)]
    if outer:return finish('retain',m,bags,ref,proposals)
    plans={}
    parents=['base','rescue/safe','rescue/strict','rescue/learn-standard','local/fixed-phrase','local/fixed-lm','style/strict',
        'style/both','style/same']+['blend/'+k for k in ('overall','strict','fp','count','slack','median','mean','agree',
              'maximum','precision','rescue','blend','local','conservative','adaptive','robust','base')]
    for parent in parents:
        if parent.startswith('blend/'):
            orig=[apply(e,e.books['blend'][parent.split('/')[1]]) for e in seq]
        else:orig=[e.run(parent) for e in seq]
        orig=[forced or out for forced,out in zip(slots,orig)]
        prior=m.measure(bags,orig)[0]
        for col in (0,1,2,7):
            opts=[candidates(e.a,e.p,e.offers,p,col) if s is None else None for p,e,s in zip(orig,seq,slots)]
            for rate in (0.,.25,.50,.75,1.):
                cfg=dict(parent=parent,col=col,amount=rate)
                out=[shrink(p,r,rate) for p,r in zip(orig,opts)]
                d=evaluate(m,bags,ref,out)
                assert d['P']==prior['P']
                if col==0 and rate in (.0,.50,.75) and parent not in ('base','blend/local','blend/maximum','blend/mean','blend/rescue','blend/base','blend/robust','blend/adaptive','blend/conservative','blend/blend'):
                    plans[parent.replace('/','-')+'-'+str(int(rate*100))]=dict(d,cfg=cfg)
                if not d['valid']:continue
                keys=['overall','frac-'+str(rate)]
                if d['strict']:keys.append('strict')
                if d['token']>=.53:keys.append('safety')
                if d['token_fpr']<=.25:keys.append('low')
                if d['P']==ref[0]['P']:keys.append('count')
                best(plans,keys,d,cfg)
    for key,d in list(plans.items()):
        if key in ('strict','overall','safety','low','count'):
            assert metric(m,bags,proposals(d['cfg']))[0]['raw']==d['raw']
    freeze('retain',ref,plans,'strict')
if __name__=='__main__':run('--final' in sys.argv)
