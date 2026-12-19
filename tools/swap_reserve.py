"""Combine the validation-selected cover with fold-specific internal caps before external scoring."""
import argparse,json,csv,gzip
from tools.swap_eval import Meter,rows,check,utility,compare,freeze,read,lockfile,final,save,OUT
from tools.swap_curve import steps,emit,bags_for,numbers,HEAD
from spanver.swap_joint import context,reserve

def run(outer):
    meter=Meter(rows())
    budget={n:r['cfg'] for n,r in read(lockfile('budget'))['validation'].items()}
    cover=read(lockfile('cover'))['validation']['overall']['cfg']
    nli=[json.loads(line) for line in (OUT/'prec-nli.jsonl').read_text('utf8').splitlines()]
    def gather(tag):
        bags=bags_for(meter,tag)
        points=[]
        for k,i,z,c,t,f,a,o in bags:
            r=meter.rows[i]
            assert r['pair_id']==nli[i][0] and len(nli[i][1])==len(c)
            points.append(context(r['model_output'],r['document_text'],nli[i][1],z,c,f,o,budget,k))
        return bags,points
    bags,pts=gather('t' if outer else 'v')
    base=check('t' if outer else 'v',bags,meter,'f')
    def apply(cfg):
        return emit(bags,[reserve(p,cfg) for p in pts],cfg['cuts'])
    if outer:
        final('reserve',bags,meter,apply)
    else:
        cb,cp=gather('c')
        folds=[[j for j,b in enumerate(cb) if b[0]==k] for k in range(5)]
        calib=[[cb[j] for j in ix] for ix in folds]
        refs=[meter.measure(x,[r[5] for r in x])[0] for x in calib]
    first=next(p for p in pts if p)
    assert set(first['margins']).isdisjoint(first['bids'])
    names=list(first['margins'])+list(first['bids'])
    best={};total=0;trials=0
    tag='t' if outer else 'v'
    with gzip.open(OUT/f'21-reserve-{tag}.csv.gz','wt',encoding='utf8',newline='') as f:
        writer=csv.writer(f,lineterminator='\n')
        writer.writerow(HEAD)
        for name in names:
            cfg=dict(cover,method=name,source='same',policy=cover['mode'])
            values=[reserve(p,cfg) for p in pts]
            for cut,m in steps(meter,bags,values):
                writer.writerow(numbers(name,'',cut,m))
                total+=1
                if m['valid']:
                    for key in ['overall']+(['strict'] if m['raw'][0]>base[0]['raw'][0] and m['raw'][1]<=base[0]['raw'][1] else []):
                        if key not in best or utility(m)>utility(best[key]):
                            best[key]=dict(m,cfg=dict(cfg,cuts=[cut]*5))
            if outer:
                continue
            co=[reserve(p,cfg) for p in cp]
            curves=[list(steps(meter,x,[co[j] for j in ix])) for ix,x in zip(folds,calib)]
            for cap in (.30,.35):
                for ratio in (.80,.90,.95,1.,1.10,1.25):
                    for kind in ('fp','count','f1'):
                        cuts=[]
                        for curve,r in zip(curves,refs):
                            acceptable=[(cut,m) for cut,m in curve if m['token_fpr']<=cap and m['answer_fpr']<=.4 and
                              (m['P']<=r['P']*ratio if kind=='count' else m['raw'][1]<=r['raw'][1]*ratio)]
                            sel=max(acceptable,key=lambda item:utility(item[1])) if kind=='f1' else acceptable[-1]
                            cuts.append(sel[0])
                        trials+=1
                        m,h=meter.measure(bags,emit(bags,values,cuts))
                        if not m['valid']:
                            continue
                        keys=['calibrated',name,kind]
                        if m['raw'][0]>base[0]['raw'][0] and m['raw'][1]<=base[0]['raw'][1]:
                            keys.extend(['capped','capped-'+kind])
                            if m['token']>=.54:
                                keys.append('balanced')
                        for key in keys:
                            if key not in best or utility(m)>utility(best[key]):
                                best[key]=dict(m,cfg=dict(cfg,cuts=cuts,cap=cap,ratio=ratio,kind=kind))
    for key,d in list(best.items()):
        m,h=meter.measure(bags,apply(d['cfg']))
        assert m['raw']==d['raw']
        best[key]=dict(compare(m,h,base),cfg=d['cfg'])
    print(total,trials,flush=True)
    if outer:
        save('reserve-diagnostic',dict(total=total,descriptive_maxima=best))
    else:
        freeze('reserve',base,best,'capped',list(best.items()))
if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--final',action='store_true')
    run(p.parse_args().final)
