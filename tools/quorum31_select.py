"""Cross-fit the final veto layer by validation document and outer target block."""
import numpy as np
from tools import veto28_select as first,clean29_select as second,proof30_select as third
from tools.veto28_select import rows,read,dump,OUT,cache,Meter,Path,fingerprint,count,choices,criterion,before,apply
from tools.vote27_fit import grouped
from tools.cross23_meter import assign
from spanver.quorum31_policy import train,score
LOCK=Path('tools/quorum31_lock.json')
METHODS=['union','two','three','family','majority','unanimous','fisher','alert','balanced','protect',
         'linear','clean','pooled','agreement']
def input_rows(ds,tag,prior):
    bags,pred,s1=first.material(ds,tag,prior)
    _,q,s2=second.material(ds,tag,prior)
    _,r,s3=third.material(ds,tag,prior)
    assert pred==q==r
    xx=[]
    for a,b,c in zip(s1,s2,s3,strict=True):
        if not a:
            assert not b and not c
            xx.append(None);continue
        xx.append(np.asarray([v[n] for v,names in ((a,first.METHODS),(b,second.METHODS),(c,third.METHODS)) for n in names]))
    return bags,pred,xx
def teachers(ds,prior):
    group,_,_=grouped(ds)
    banks=[[] for _ in range(5)]
    for tag in ['v','mirror']:
        bags,pp,X=input_rows(ds,tag,prior)
        for (_,i,u,z),p,x in zip(bags,pp,X,strict=True):
            if x is None:continue
            assert i>=551
            g=ds[i]['spans']
            hit=bool(assign([dict(start=l,end=h) for l,h in p],g))
            banks[u].append((group[i],x,float(hit),float(bool(g))))
    models={}
    for u,b in enumerate(banks):
        for k in range(6):
            sample=[r for r in b if r[0]!=k]
            _,xx,h,d=zip(*sample)
            # Two orientations within this outer block together carry one pair's weight.
            models[u,k]=train(np.stack(xx),np.array(h),np.array(d),np.full(len(h),.5))
    return models,group
def material(ds,tag,prior):
    models,groups=teachers(ds,prior)
    bags,pred,X=input_rows(ds,tag,prior)
    out=[]
    for (k,i,u,z),x in zip(bags,X,strict=True):
        assert (tag in ('v','mirror'))==(i>=551)
        out.append(score(x,models[u,groups[i] if i>=551 else 5]) if x is not None else {})
    return bags,pred,out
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
    files=['spanver/quorum31_policy.py','tools/quorum31_select.py','tools/quorum31_measure.py',
           'tools/shape25_lock.json','tools/veto28_select.py','tools/veto28_measure.py','tools/clean29_select.py',
           'tools/proof30_select.py','spanver/veto28_policy.py','spanver/clean29_policy.py','spanver/proof30_policy.py']
    lock=dict(protocol='e62755e53a8dbf7d71fe9a8f1349506231e51227',chosen=chosen,prior=prior,
          plans={k:v['cfg'] for k,v in plans.items()},inputs={**old['inputs'],**{f:fingerprint(f) for f in files}})
    dump(LOCK,lock)
    dump(OUT/'31-val.json',dict(base=base,chosen=chosen,plans=plans))
    from tools.pivot_prepare import store
    store('31-curve',curves)
if __name__=='__main__':main()
