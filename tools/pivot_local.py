import sys
from spanver.pivot_local import segment,choose,invent
from tools.pivot_lab import view,pair,finish,freeze,evaluate,best,utility
def run(outer):
    m,bags=view('t' if outer else 'v')
    ref=pair(m,bags,outer)
    memo={}
    def apply(cfg):
        mode=cfg['mode']
        if cfg['policy']=='invent':
            return [invent(parts,p,mode) for k,i,p,x,parts in bags]
        if mode not in memo:
            memo[mode]=[segment(parts,p,mode) for k,i,p,x,parts in bags]
        return [choose(opts,b[2],cfg) for b,opts in zip(bags,memo[mode])]
    if outer:
        return finish('local',m,bags,ref,apply)
    plans={}
    for mode in ('bind','phrase','lm','nli','mixed'):
        for keep in (0.,.5,.6,.7):
            for threshold in (0.,.06,.12,.2,.32,.45):
                cfg=dict(policy='region',mode=mode,keep=keep,min=threshold)
                d=evaluate(m,bags,ref,apply(cfg))
                assert d['P']==ref[0]['P']
                if threshold==.12 and keep==.5:
                    plans['fixed-'+mode]=dict(d,cfg=cfg)
                if d['valid']:
                    best(plans,[mode,'overall']+(['protect'] if keep>=.5 else []),d,cfg)
    for mode in ('always','vacant','new'):
        cfg=dict(policy='invent',mode=mode)
        d=evaluate(m,bags,ref,apply(cfg))
        plans['fact-'+mode]=dict(d,cfg=cfg)
    chosen=max((n for n in plans if plans[n]['valid']),key=lambda n:utility(plans[n]))
    freeze('local',ref,plans,chosen)
if __name__=='__main__':run('--final' in sys.argv)
