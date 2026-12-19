import argparse
from spanver.swap_policy import rotate
from tools.swap_eval import Meter,rows,inputs,compare,utility,freeze,check,final

def rules():
    for mode in ('trim','join','replace','split','near','restore','reverse','support','discard','swap'):
        for votes in (1,2,3):
            for n in ((-12,-6,0,4,8,12,16,20,28) if mode in ('trim','join','replace','split') else
                    (1,2,3,5,7,10,14,19,24)):
                for d in ((.02,.05,.10,.15) if mode=='swap' else (0,)):
                    yield dict(mode=mode,votes=votes,t=n/100,drop=d)

def run(outer):
    bags=list(inputs('t' if outer else 'v'))
    meter=Meter(rows())
    def apply(cfg):
        return [rotate(z,c,f,o,cfg) for k,i,z,c,t,f,a,o in bags]
    if outer:
        return final('first',bags,meter,apply)
    base=check('v',bags,meter,'f')
    pool={}
    log=[]
    for cfg in rules():
        m,h=meter.measure(bags,apply(cfg))
        d=dict(compare(m,h,base),cfg=cfg)
        log.append((cfg['mode'],d))
        if d['valid'] and (d['lost']+d['recovered'] or d['delta_fp']):
            pool.setdefault(cfg['mode'],[]).append(d)
    best={n:max(lst,key=utility) for n,lst in pool.items()}
    for n,ds in pool.items():
        if n not in best:
            continue
        print(n,*best[n]['raw'][:3],round(best[n]['span'],4))
    chosen=max(best,key=lambda n:utility(best[n]))
    if utility(best[chosen])<=utility(base[0]):
        chosen='baseline'
    freeze('first',base,best,chosen,log)
if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--final',action='store_true')
    run(p.parse_args().final)
