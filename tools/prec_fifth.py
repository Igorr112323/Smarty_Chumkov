"""Study 20E. Width-specific FPR calibration on C; caps and method selected on val."""
import argparse
from pathlib import Path
from tools.prec_study import cleanout,utility,data,BASE,read,save
from tools.prec_ruf import register
from tools.mass_meter import tally,delta,acceptable
from tools.prec_second import calibration
from tools.prec_fourth import build,prepare
from spanver.prec_strata import options,decode
LOCK=Path('tools/prec_fifth_lock.json')
def rank(bags,mode):
    return {k:[(i,z,options(z,c,p,d,mode)) for i,z,c,(p,d) in seq] for k,seq in bags.items()}

def predict(bags,cfg):
    return [(k,i,decode(z,g,cfg['cuts'][k],cfg['extra'])) for k,seq in bags.items() for i,z,g in seq]

def calibrate(rows,seq,ranked):
    # Local spans consume a false-response allowance on clean C answers.
    # Wide spans instead consume a false-token allowance on C.
    clean=[g[0][0][0] if g and g[0] else -100. for i,z,g in ranked if not rows[i]['spans']]
    clean.sort(reverse=True)
    local=[clean[int(len(clean)*t)]+1e-9 for t in (.04,.08,.13,.18,.23,.28,.34)]
    wide=calibration(rows,seq,[g[1][0] if g and g[1] else None for i,z,g in ranked],
                     dict(how='base'),(.115,.16,.205,.24,.275,.305,.335))
    return local,wide

def val(rows,ds,models):
    train,_=prepare(rows,ds,'c',models)
    valid,_=prepare(rows,ds,'v',models)
    meter=tally(rows)
    base,old=meter([(k,i,z['base']) for k,seq in valid.items() for i,z,_,_ in seq])
    best={};log=[]
    for mode in ('votes','stack','consensus','experts','weak','contrast'):
        props=rank(valid,mode);cr=rank(train,mode)
        cals=[calibrate(rows,train[k],cr[k]) for k in range(5)]
        for j in range(7):
            for w in range(7):
                for extra in (False,True):
                    name=mode+('-multi' if extra else '')
                    cfg=dict(mode=mode,extra=extra,local=j,wide=w,cuts=[[l[j],u[w]] for l,u in cals])
                    m,h=meter(predict(props,cfg))
                    entry=dict(config=cfg,micro=m,change=delta(base,old,m,h),eligible=acceptable(m))
                    log.append(entry)
                    if acceptable(m) and (name not in best or utility(entry)>utility(best[name])):
                        best[name]=entry
        print(mode,flush=True)
    pool=[z for z in log if z['eligible'] and z['micro']['token']['FPR']<=.225]
    if pool:
        best['robust']=max(pool,key=utility)
    top=max(best,key=lambda n:utility(best[n]))
    save(LOCK,dict(baseline=base,chosen=top,validation=best,plans={n:v['config'] for n,v in best.items()}))
    save(BASE/'prec-fifth-val.json',log,True)
    print(top,best[top]['micro']['span'],flush=True)

def final(rows,ds,models):
    plans=read(LOCK)['plans']
    test,mx=prepare(rows,ds,'t',models)
    def apply(cfg):
        return predict(rank(test,cfg['mode']),cfg)
    cleanout(rows,mx,plans,apply,LOCK,'prec-fifth')

if __name__=='__main__':
    register()
    arg=argparse.ArgumentParser()
    arg.add_argument('--final',action='store_true')
    rows=data()
    (final if arg.parse_args().final else val)(rows,build(rows),read(BASE/'prec-vector-models.json'))
