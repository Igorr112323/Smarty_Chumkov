"""A-only sparse text pattern models, calibrated on C and selected on val."""
import sys
from tools.pivot_prepare import cache,read
from tools.pivot_lab import pair,view,evaluate,best,freeze,finish,path
from tools.swap_curve import steps
from spanver.pivot_frame import signal,value
from spanver.pivot_local import segment,choose
from spanver.pivot_rescue import final
def inputs(tag,bags,mode):
    heads=cache('scores-'+tag)['all'];styles=cache('style-'+tag)
    return [signal(x,p,s,fr,mode) for (k,i,p,x,parts),s,fr in zip(bags,heads,styles,strict=True)]
def run(outer):
    tag='t' if outer else 'v'
    m,bags=view(tag);ref=pair(m,bags,outer)
    rules=read(path('local'))['plans']
    geo={}
    for key in ['overall','fixed-phrase','fixed-lm','fixed-mixed']:
        cfg=rules[key]['cfg']
        group=[]
        for k,i,p,x,parts in bags:
            q=dict(p,base=[p['chosen']]) if p['active'] else p
            group.append(choose(segment(parts,q,cfg['mode']),q,cfg))
        geo[key]=group
    memo={}
    def apply(cfg):
        name=cfg['mode']
        if name not in memo:memo[name]=inputs(tag,bags,name)
        return [final(p,e,value(p,z,cfg['rate'],cfg['side']),cfg['cuts'][k])
            for (k,i,p,x,parts),e,z in zip(bags,geo[cfg['edge']],memo[name])]
    if outer:return finish('style',m,bags,ref,apply)
    mc,cb=view('c')
    groups=[[j for j,q in enumerate(cb) if q[0]==k] for k in range(5)]
    cal=[[(*cb[j],list(map(tuple,cb[j][2]['base']))) for j in ix] for ix in groups]
    references=[mc.measure(seq,[q[5] for q in seq])[0] for seq in cal]
    plans={}
    for mode in ('style','broad','novel','balance','partial','agreement','explain'):
        cf=inputs('c',cb,mode)
        for rate in (.25,.6,1.,1.6):
            for side in ('both','restore','protect','filter'):
                cs=[value(b[2],v,rate,side) for b,v in zip(cb,cf)]
                tables=[list(steps(mc,seq,[None if cs[j] is None else (cs[j],tuple(cb[j][2]['chosen'])) for j in ix])) for ix,seq in zip(groups,cal)]
                for cap in ('zero','fp','count','slack'):
                    cuts=[]
                    for tab,r in zip(tables,references):
                        allowed=[t for t,v in tab if v['token_fpr']<=.35 and v['answer_fpr']<=.4 and
                                (cap!='fp' or v['raw'][1]<=r['raw'][1]) and (cap!='count' or v['P']<=r['P'])
                                and (cap!='slack' or v['P']<=r['P']*1.10)]
                        cuts.append(0. if cap=='zero' else (allowed[-1] if allowed else 10.))
                    for edge in geo:
                        cfg=dict(mode=mode,rate=rate,side=side,cap=cap,cuts=cuts,edge=edge)
                        d=evaluate(m,bags,ref,apply(cfg))
                        if not d['valid']:continue
                        keys=[mode,'overall',side,cap,'edge-'+edge]
                        if d['strict']:
                            keys+=['strict','strict-'+mode]
                            if d['token']>=ref[0]['token']:keys.append('stable')
                        if d['P']==ref[0]['P']:keys.append('same')
                        best(plans,keys,d,cfg)
        print(mode,flush=True)
    freeze('style',ref,plans,'strict')
if __name__=='__main__':run('--final'in sys.argv)
