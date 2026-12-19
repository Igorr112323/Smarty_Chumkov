"""A-only probability heads. Test each new signal at matched settings and after val selection."""
import sys,numpy as np
from tools.pivot_lab import view,pair,finish,freeze,evaluate,best,utility
from tools.pivot_prepare import cache
from tools.swap_eval import summarize
from spanver.pivot_score import decode,decision
def run(outer):
    tag='t' if outer else 'v'
    m,bags=view(tag);ref=pair(m,bags,outer)
    scored=cache('scores-'+tag)
    def apply(cfg):
        return [decode(b[2],s,cfg) for b,s in zip(bags,scored[cfg['head']],strict=True)]
    if outer:return finish('rank',m,bags,ref,apply)
    plans={};costs=np.array([m.one(b[1],tuple(map(tuple,b[2]['base'])))[0] for b in bags])
    empty=np.array([m.one(b[1],())[0] for b in bags])
    dif=empty-costs
    margin=np.array([b[2]['margin'] for b in bags])
    active=np.array([b[2]['active'] for b in bags])
    issued=np.array([bool(b[2]['base']) for b in bags])
    for name,obs in scored.items():
        fixed=dict(head=name,signal='risk',restore=.56,remove=.22,gap=.14,where='claim')
        plans['fixed-'+name]=dict(evaluate(m,bags,ref,apply(fixed)),cfg=fixed)
        for where in ('original','claim'):
            rule=dict(fixed,where=where,gap=10,restore=-100,remove=-100)
            cand=np.array([m.one(b[1],tuple(map(tuple,out)))[0] for b,out in zip(bags,apply(rule))])
            add=cand-costs
            for signal in ('answer','row','risk','conditional','assured','confirm','fresh','local'):
                sc=np.array([decision(b[2],z,signal) for b,z in zip(bags,obs)])
                for gap in (.05,.14,.28,.55):
                    permit=active&~issued&(margin>=-gap)
                    suppress=active&issued&(margin<gap)
                    choices=[(r,add[permit&(sc>=r)].sum(axis=0)) for r in (.38,.46,.54,.62,.72,.8)]
                    for remove in (0.,.12,.20,.28,.36,.42):
                        raw=costs.sum(axis=0)+dif[suppress&(sc<remove)].sum(axis=0)
                        for restore,returns in choices:
                            cfg=dict(head=name,signal=signal,where=where,gap=gap,restore=restore,remove=remove)
                            d=summarize((raw+returns).tolist())
                            if not d['valid']:continue
                            keys=[name,'overall']
                            if d['raw'][0]>ref[0]['raw'][0] and d['raw'][1]<=ref[0]['raw'][1]:
                                keys+=['strict']
                                if d['token']>=ref[0]['token']:keys+=['no_loss']
                            if d['P']==ref[0]['P']:keys+=['same']
                            best(plans,keys,d,cfg)
        print(name,flush=True)
    for name in scored:
        cfg=dict(plans['all']['cfg'],head=name)
        plans['matched-'+name]=dict(evaluate(m,bags,ref,apply(cfg)),cfg=cfg)
    for name in ('all','extra','numbers','identity'):
        cfg=dict(plans['extra']['cfg'],head=name)
        plans['new-'+name]=dict(evaluate(m,bags,ref,apply(cfg)),cfg=cfg)
    for k,d in list(plans.items()):
        v=evaluate(m,bags,ref,apply(d['cfg']))
        assert d['raw']==v['raw']
        plans[k]=dict(v,cfg=d['cfg'])
    freeze('rank',ref,plans,'strict' if 'strict' in plans else 'overall')
if __name__=='__main__':run('--final' in sys.argv)
