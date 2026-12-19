"""One shared cut per method, fitted using only val. The half-removal curve is diagnostic."""
from collections import defaultdict
from pathlib import Path
import json
from tools.steady24_measure import OUT,rows,read,dump,cache,Meter,fingerprint
from tools.swap_eval import summarize
from tools.shape25_measure import execute as before
from spanver.veto28_policy import risk,apply
LOCK=Path('tools/veto28_lock.json')
METHODS=['plain','hard','mask','consensus','guard','majority','conservative','shape']
def material(ds,tag,prior):
    bags=cache('24-state-'+tag)
    prob=cache('25-shape');post=cache('28-veto')
    pred=before(ds,bags,prior)
    scores=[]
    for (k,i,u,z),pp in zip(bags,pred,strict=True):
        assert (tag in ('v','mirror'))==(i>=551)
        key=str((u,i))
        scores.append(risk(z,prob[key],post[key]) if pp else {})
    return bags,pred,scores
def count(m,item):
    bags,pred,_=item
    value,h=m.measure(bags,pred,True)
    return dict(value,clean_fp=sum(len(p) for (_,i,*_),p in zip(bags,pred) if not m.rows[i]['spans']))
def details(base,totals):
    v=summarize(totals[:-1])
    clean=totals[-1]
    tp=base['raw'][0]-v['raw'][0]
    dfp=base['raw'][1]-v['raw'][1]
    off=base['clean_fp']-clean
    return dict(v,clean_fp=clean,removed_clean=off,lost=tp,removed_other=dfp-off,gain=off-5*tp-(dfp-off))
def criterion(pair,cut):
    return (min(t['gain'] for t in pair),-sum(t['lost'] for t in pair),min(t['token'] for t in pair),-cut)
def choices(m,items,base,method):
    totals=[a['raw']+[a['clean_fp']] for a in base]
    events=defaultdict(list)
    for channel,(bags,pred,scores) in enumerate(items):
        for (_,i,*_),pp,r in zip(bags,pred,scores,strict=True):
            if not pp or not r:continue
            cost=m.one(i,tuple(map(tuple,pp)))[0]
            empty=m.one(i,())[0]
            diff=[x-y for x,y in zip(empty,cost)]+[-len(pp) if not m.rows[i]['spans'] else 0]
            events[r[method]].append((channel,diff))
    best={};curve=[]
    for t in sorted(events):
        for k,diff in events[t]:
            totals[k]=[x+y for x,y in zip(totals[k],diff)]
        pair=[details(a,r) for a,r in zip(base,totals)]
        key=criterion(pair,t)
        record=dict(cfg=dict(method=method,cut=t),views=pair)
        curve.append([t,*[v['raw'][:3]+[v['clean_fp']] for v in pair]])
        for name in ['zero','limited','half']:
            if name=='zero' and any(v['lost'] for v in pair):continue
            if name=='limited' and any(v['lost']>.04*a['raw'][0] or v['span']<a['span']
                                        for a,v in zip(base,pair)):continue
            candidate=key
            if name=='half':
                candidate=(-sum(abs(.5-v['removed_clean']/a['clean_fp']) for v,a in zip(pair,base)),*key)
            if name not in best or candidate>best[name][0]:best[name]=(candidate,record)
    return {k:v for k,(_,v) in best.items()},curve
def main():
    ds=rows();meter=Meter(ds)
    old=read(Path('tools/shape25_lock.json'));prior=old['prior']
    items=[material(ds,tag,prior) for tag in ['v','mirror']]
    base=[count(meter,item) for item in items]
    assert all(v['raw']==read(OUT/'25-val.json')[t]['fixed']['raw'] for v,t in zip(base,['v','mirror']))
    plans={};order=[];curves={}
    for name in METHODS:
        modes,curves[name]=choices(meter,items,base,name)
        for label,plan in modes.items():
            ident=name+'-'+label
            for (bags,pp,rr),v in zip(items,plan['views']):
                fresh=[apply(p,r,plan['cfg']) for p,r in zip(pp,rr)]
                chk=count(meter,(bags,fresh,rr))
                assert chk['raw']==v['raw'] and chk['clean_fp']==v['clean_fp']
            plans[ident]=plan
            if label=='limited':order.append((criterion(plan['views'],plan['cfg']['cut']),ident))
        print(name,{k:[(z['removed_clean'],z['lost']) for z in e['views']] for k,e in modes.items()},flush=True)
    chosen=max(order)[1] if order and max(order)[0][0]>0 else 'baseline'
    print('chosen',chosen,'clean',[x['clean_fp'] for x in base])
    files=['spanver/veto28_mask.py','spanver/veto28_policy.py','tools/veto28_inputs.py',
           'tools/veto28_fit.py','tools/veto28_select.py','tools/shape25_lock.json']
    lock=dict(protocol='a572d97468b17e28ba701326f6f61222b3775e44',chosen=chosen,prior=prior,
          plans={k:v['cfg'] for k,v in plans.items()},inputs={**old['inputs'],**{f:fingerprint(f) for f in files}})
    dump(LOCK,lock)
    dump(OUT/'28-val.json',dict(base=base,chosen=chosen,plans=plans))
    from tools.pivot_prepare import store
    store('28-curve',curves)
if __name__=='__main__':main()
