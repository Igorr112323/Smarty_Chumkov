"""Fit the cut on excluded validation groups. Do not use outer metrics."""
from tools.veto28_select import rows,read,dump,OUT,cache,Meter,Path,fingerprint,count,choices,criterion,before,apply
from spanver.clean29_policy import risk
LOCK=Path('tools/clean29_lock.json')
METHODS=['direct','style','fine','evidence','transfer','compact','agreement','miss','consensus','corroborate','appearance']
def material(ds,tag,prior):
    bags=cache('24-state-'+tag)
    post=cache('29-veto')
    pred=before(ds,bags,prior)
    scores=[]
    for (k,i,u,z),pp in zip(bags,pred,strict=True):
        assert (tag in ('v','mirror'))==(i>=551)
        scores.append(risk(z,post[str((u,i))]) if pp else {})
    return bags,pred,scores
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
    files=['spanver/clean29_policy.py','tools/clean29_fit.py','tools/clean29_select.py','tools/clean29_measure.py',
           'tools/shape25_lock.json','tools/veto28_select.py','tools/veto28_measure.py','tools/veto28_fit.py']
    lock=dict(protocol='1f2518760271696b39950c9e5d37606db676f7ea',chosen=chosen,prior=prior,
          plans={k:v['cfg'] for k,v in plans.items()},inputs={**old['inputs'],**{f:fingerprint(f) for f in files}})
    dump(LOCK,lock)
    dump(OUT/'29-val.json',dict(base=base,chosen=chosen,plans=plans))
    from tools.pivot_prepare import store
    store('29-curve',curves)
if __name__=='__main__':main()
