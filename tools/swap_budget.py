"""Constrain false alarms, total output and token FP on calibration C, never on the test cohort."""
import argparse
from tools.swap_eval import Meter,rows,compare,utility,freeze,check,final
from tools.swap_curve import bags_for,steps,emit,MODES
from spanver.swap_budget import suggestion

def suggest(bags,n,w):
    return [suggestion(z,c,b,o,n,w) for k,i,z,c,t,b,a,o in bags]

def val(meter):
    bags=bags_for(meter,'v')
    base=check('v',bags,meter,'f')
    cal=bags_for(meter,'c')
    cs=[[x for x in cal if x[0]==k] for k in range(5)]
    references=[meter.measure(seq,[x[5] for x in seq])[0] for seq in cs]
    log=[];best={}
    for n in (*MODES,'limited','two_pass','ranked','compete','priority'):
        for w in (.0,.2,.4,.6,.8,1.):
            scores=suggest(bags,n,w)
            tables=[list(steps(meter,seq,suggest(seq,n,w))) for seq in cs]
            for token in (.225,.275,.305,.335,.35):
                for rule,ratio in [('count',.95),('count',1.),('count',1.12),('fp',.95),('fp',1.),('fp',1.15),('free',1.)]:
                    cuts=[]
                    for ref,table in zip(references,tables):
                        pool=[(cut,m) for cut,m in table if m['token_fpr']<=token and m['answer_fpr']<=.38
                             and (rule!='count' or m['P']<=ref['P']*ratio)
                             and (rule!='fp' or m['raw'][1]<=ref['raw'][1]*ratio)]
                        cuts.append(pool[-1][0] if pool else 10.)
                    m,h=meter.measure(bags,emit(bags,scores,cuts))
                    cfg=dict(method=n,w=w,cuts=cuts,token=token,rule=rule,ratio=ratio)
                    d=dict(compare(m,h,base),cfg=cfg)
                    log.append((n,d))
                    if not m['valid']:
                        continue
                    keys=[n,'overall']
                    if d['step']:
                        keys.extend(['strict','strict-'+rule])
                    if m['token_fpr']<=.235:
                        keys.append('stable')
                    for key in keys:
                        if key not in best or utility(d)>utility(best[key]):
                            best[key]=d
        print(n,flush=True)
    freeze('budget',base,best,'overall',log)

def run(outer):
    meter=Meter(rows())
    if not outer:
        return val(meter)
    bags=bags_for(meter,'t')
    def apply(cfg):
        return emit(bags,suggest(bags,cfg['method'],cfg['w']),cfg['cuts'])
    final('budget',bags,meter,apply)
if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--final',action='store_true')
    run(p.parse_args().final)
