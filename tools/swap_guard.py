"""Hold count fixed for replacements. Evaluate small exchange rules on validation."""
import argparse
from tools.swap_eval import Meter,rows,inputs,compare,utility,freeze,check,final
from spanver.swap_guard import select,decorate
def rules():
    yield dict(mode='same_count',edge=0.)
    for mode in ('shortlist','subset','substitute','expected','two_views'):
        for edge in (-.03,0.,.015,.035,.06,.10):
            yield dict(mode=mode,edge=edge)
    for drop in (.01,.025,.05,.08,.12):
        yield dict(mode='drop',edge=0.,drop=drop)
        for mode in ('one_in','near_saved'):
            for gap in (.02,.05,.08,.12,.16):
                for length in (25,50,90):
                    for need in (2,3):
                        yield dict(mode=mode,edge=0.,gap=gap,length=length,need=need,drop=drop)
def run(outer):
    sample=rows()
    bags=list(inputs('t' if outer else 'v'))
    meter=Meter(sample)
    for k,i,z,c,*_ in bags:
        decorate(sample[i]['model_output'],c)
    def apply(cfg):
        return [select(c,o,f,cfg) for k,i,z,c,t,f,a,o in bags]
    if outer:
        return final('guard',bags,meter,apply)
    base=check('v',bags,meter,'f')
    best={};log=[]
    for cfg in rules():
        m,h=meter.measure(bags,apply(cfg))
        d=dict(compare(m,h,base),cfg=cfg)
        name=cfg['mode']
        log.append((name,d))
        if d['valid'] and (name not in best or utility(d)>utility(best[name])):
            best[name]=d
    pool=[d for n,d in log if d['valid'] and d['step']]
    if pool:
        best['positive_only']=max(pool,key=utility)
    chosen=max(best,key=lambda n:utility(best[n]))
    if utility(best[chosen])<=utility(base[0]):
        chosen='baseline'
    freeze('guard',base,best,chosen,log)
if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--final',action='store_true')
    run(p.parse_args().final)
