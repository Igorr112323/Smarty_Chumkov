"""Fit a final exchange gate exclusively on each fold's C, search cutoffs on external validation."""
import argparse,math,numpy as np
from pathlib import Path
from tools.swap_eval import Meter,rows,utility,check,compare,final,freeze,save,read
from tools.swap_curve import bags_for,steps,emit
from spanver.swap_exchange import example,proposal

def fit(values,labels):
    x=np.array(values)
    std=x.std(axis=0).clip(min=.10)
    mean=x.mean(axis=0)
    X=np.column_stack([np.ones(len(x)),(x-mean)/std])
    beta=np.zeros((X.shape[1],3))
    y=np.asarray(labels,dtype=float)
    # Fixed shrinkage is important with ~110 calibration answers.
    for _ in range(12):
        for j in range(3):
            b=beta[:,j]
            penalty=np.eye(len(b))*25.
            penalty[0,0]=.7
            p=1./(1.+np.exp(-np.clip(X@b,-25,25)))
            h=(X.T*(p*(1-p)))@X+penalty
            b-=np.linalg.solve(h,X.T@(p-y[:,j])+penalty@b)
    coef=beta[1:]/std[:,None]
    return np.vstack([beta[0]-mean@coef,coef]).T.tolist()

def train(meter,cal):
    heads=[]
    for k in range(5):
        inputs=[];targets=[]
        for fold,i,z,c,t,f,a,o in cal:
            if fold!=k:
                continue
            item=example(z,c,f,o)
            if not item:
                continue
            cell,x=item
            raw,_=meter.one(i,(cell['lr'],))
            inputs.append(x)
            targets.append([raw[0],bool(meter.rows[i]['spans']),raw[3]/max(raw[3]+raw[4],1)])
        heads.append(fit(inputs,targets))
    return heads

def run(outer):
    meter=Meter(rows())
    bags=bags_for(meter,'t' if outer else 'v')
    path=Path('tools/swap_exchange_heads.json')
    if outer:
        models=read(path)
    else:
        import json
        models=train(meter,bags_for(meter,'c'))
        path.write_text(json.dumps(models,separators=(',',':'))+'\n','utf8')
    inputs=[(k,example(z,c,f,o)) for k,i,z,c,t,f,a,o in bags]
    def values(n,p):
        return [proposal(x,models[k],n,p) for k,x in inputs]
    def apply(cfg):
        return emit(bags,values(cfg['kind'],cfg['penalty']),cfg['cut'])
    if outer:
        return final('exchange',bags,meter,apply)
    best={};n=0
    base=check('v',bags,meter,'f')
    for kind in ('learn','select','pair','regular','protect'):
        for penalty in (0.,.04,.075,.11,.17,.24,.30):
            for cut,m in steps(meter,bags,values(kind,penalty)):
                n+=1
                if not m['valid']:
                    continue
                cfg=dict(kind=kind,penalty=penalty,cut=cut)
                keys=[kind,'overall']
                if m['raw'][0]>base[0]['raw'][0] and m['raw'][1]<=base[0]['raw'][1]:
                    keys.extend(['strict-'+kind,'strict'])
                if m['token_fpr']<=.235:
                    keys.append('stable')
                for key in keys:
                    if key not in best or utility(m)>utility(best[key]):
                        best[key]=dict(m,cfg=cfg)
    for key,c in best.items():
        m,h=meter.measure(bags,apply(c['cfg']))
        assert m['raw']==c['raw']
        best[key]=dict(compare(m,h,base),cfg=c['cfg'])
    print(n)
    freeze('exchange',base,best,'overall',list(best.items()))
if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--final',action='store_true')
    run(p.parse_args().final)
