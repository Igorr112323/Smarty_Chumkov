"""Estimate which signals can veto a false alarm. Tune only on validation."""
from tools.pivot_lab import freeze,finish,evaluate,best,metric
from tools.pivot_runtime import inputs
from tools.pivot_prepare import cache
from tools.swap_curve import steps
from spanver.pivot_retain import predict
from spanver.pivot_fact import detect
from spanver.pivot_veto import signals,decide
import sys
def run(outer):
    tag='t' if outer else 'v'
    m,bags,ref,seq=inputs(tag,True,('blend','retain'))
    scores=[signals(e,v) for e,v in zip(seq,cache('forest-'+tag),strict=True)]
    slots=[detect(e.a,m.rows[b[1]]['document_text']) for e,b in zip(seq,bags)]
    memo={}
    def proposal(key):
        if key not in memo:
            memo[key]=[predict(e,e.books['retain'][key],s) for e,s in zip(seq,slots)]
        return memo[key]
    def apply(cfg):
        return [decide(e,p,s,v,cfg) for e,p,s,v in zip(seq,proposal(cfg['parent']),slots,scores)]
    if outer:return finish('veto',m,bags,ref,apply)
    plans={}
    parents=['overall','strict','safety','low','rescue-strict-0','rescue-learn-standard-0',
        'style-both-0','style-strict-0','local-fixed-phrase-0','blend-precision-50','blend-median-50',
        'blend-overall-50','blend-strict-0','blend-agree-50','blend-fp-0','blend-count-0','blend-slack-0']
    for parent in parents:
        pp=proposal(parent)
        init=metric(m,bags,pp)[0]
        stream=[(*b,list(map(tuple,p))) for b,p in zip(bags,pp)]
        for name in scores[0]:
            for weak in (False,True):
                vals=[(s[name],tuple(p[0])) if p and not forced and not (weak and b[2]['base']) else None
                      for s,p,forced,b in zip(scores,pp,slots,bags)]
                for threshold,d in steps(m,stream,vals):
                    if not d['valid'] or d['P']>=init['P']:continue
                    cfg=dict(parent=parent,signal=name,limit=threshold,weak_only=weak)
                    keys=['overall',parent,'signal-'+name]
                    if d['raw'][0]>=init['raw'][0]:keys.append('no_drop')
                    if d['raw'][0]>=ref[0]['raw'][0] and d['raw'][1]<=ref[0]['raw'][1]:
                        keys+=['strict']
                        if d['token']>=ref[0]['token']:keys+=['balanced']
                    if d['token']>=.53:keys.append('safe')
                    if d['raw'][1]<=.90*init['raw'][1]:keys+=['precision']
                    best(plans,keys,d,cfg)
        print(parent,flush=True)
    for name,d in list(plans.items()):
        m0=evaluate(m,bags,ref,apply(d['cfg']))
        assert m0['raw']==d['raw']
        plans[name]=dict(m0,cfg=d['cfg'])
    freeze('veto',ref,plans,'strict' if 'strict' in plans else 'overall')
if __name__=='__main__':run('--final' in sys.argv)
