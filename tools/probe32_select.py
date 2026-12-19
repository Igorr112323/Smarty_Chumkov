"""Fixed cross-attention probes. Thresholds see val views only."""
from tools.veto28_select import rows,read,dump,OUT,cache,Meter,Path,fingerprint,count,choices,criterion,before,apply
from spanver.probe32_policy import risk,METHODS
def score_hash():
    import hashlib,gzip
    return hashlib.sha256(gzip.decompress((OUT/'pivot-32-probe.gz').read_bytes())).hexdigest()
LOCK=Path('tools/probe32_lock.json')
def material(ds,tag,prior):
    bags=cache('24-state-'+tag)
    evidence=cache('32-probe')
    pred=before(ds,bags,prior)
    scores=[]
    for (k,i,u,z),pp in zip(bags,pred,strict=True):
        assert (tag in ('v','mirror'))==(i>=551)
        scores.append(risk(z,pp,evidence[str((u,i))]))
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
    files=['spanver/probe32_policy.py','tools/probe32_fit.py','tools/probe32_extract.py','tools/probe32_measure.py',
           'tools/steady24_fit.py','out/28-mining.json',
           'tools/probe32_select.py','tools/shape25_lock.json','tools/veto28_select.py','tools/veto28_measure.py']
    lock=dict(score_hash=score_hash(),protocol='91abc3c55be3c42d79f792dc1e78e1ec7fc5de69',chosen=chosen,prior=prior,
          plans={k:v['cfg'] for k,v in plans.items()},inputs={**old['inputs'],**{f:fingerprint(f) for f in files}})
    dump(LOCK,lock)
    dump(OUT/'32-val.json',dict(base=base,chosen=chosen,plans=plans))
    from tools.pivot_prepare import store
    store('32-curve',curves)
if __name__=='__main__':main()
