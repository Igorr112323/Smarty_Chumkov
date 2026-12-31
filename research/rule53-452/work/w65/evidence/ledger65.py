from evidence65 import *
SCRIPT=Path(__file__).resolve()
ALL=[s+str(k)for s in ['v7','gkf']for k in range(5)]+['full']
def compile_evidence():
    reg=validate();order=['gfit','credit','ridge']
    plain=read(U/'refplay/complete.json')
    steps={k:read(U/k/'a1/complete.json')for k in order}
    assert plain['train_only'] and plain['checks']==8816 and plain['call_count']==4408
    assert set(ALL)==set(plain['fits']) and len(ALL)==11
    for name in order:assert set(steps[name]['proof'])==set(ALL)
    info=[];totals=[];receipts=[]
    for label in ALL:
        location=U/'refit/first'/label
        rec=read(location/'complete.json',plain['fits'][label])
        assert rec['label']==label and rec['ref61_equal'] and len(rec['part'])==7
        check(location/'begin.json',rec['begin'])
        z=read(location/'design.json',rec['design']);source=z['source']
        assert z['begin']==rec['begin'] and z['design']==rec['final_design']
        assert rec['rejected']==source['rejected_v19']==1218
        assert rec['positive']==z['positive'] and rec['candidates']==z['n']
        assert rec['donor_crossings']==source['crossings']==0 and source['sources_verified']
        a,c,t=rec['training_lengths']
        assert a==source['gold'] and sum([a,c,t])==551
        assert rec['used']==sum(source['sources'].values())+source['retained']
        state=json.loads(zlib.decompress(check(location/'base.z',rec['exported']).read_bytes()))['base']
        assert set(state)=={'D1','gate','fast','style'} and digest(state)==rec['activated']
        assert all(digest(v)==rec['part'][n] for n,v in state.items())
        if label=='full':
            assert a==551 and c==t==0
            historical=V/'oldref/model.json.z'
            old=json.loads(zlib.decompress(check(historical,read(V/'oldref/full.fits.json')['sha']).read_bytes()))
            assert {k:digest(y) for k,y in old.items()}==rec['part'] and digest(old)==rec['model']
        else:
            assert a>c>0 and t>0
            control=read(U/'refplay'/label/'complete.json',plain['reports'][label])
            assert control['model']==rec['model'] and control['calls']==2*(c+t)
            assert control['checks']==2*control['calls'] and control['comparison']['different']==0
            assert rec['part']['fast']==control['layout']['fast']
        hashset={name:steps[name]['proof'][label]for name in order}
        folders={name:U/name/'a1'/label for name in order}
        certs=[read(folders[s]/'complete.json',hashset[s])for s in order]
        for n,item in zip(order,certs,strict=True):
            check(folders[n]/'start.json',item['start'])
        gp,cr,rg=certs
        assert gp['fit_rows']==cr['fit']==rg['fit']==rec['fit_rows']
        assert gp['n']==cr['training']==rg['training']==a
        assert gp['active']==cr['gp']==rg['gp']==sha(folders['gfit']/'active.json')
        assert gp['model']==sha(folders['gfit']/'weights.json')
        assert cr['weights']==rg['credit']==sha(folders['credit']/'weights.json')
        assert rg['weights']==sha(folders['ridge']/'weights.json')
        assert cr['record']==rg['record'] and gp['nested']==cr['nested']==rg['nested']
        assert cr['fast']==rg['fast'] and all(r['prior_equal'] for r in certs)
        assert cr['fit_twice'] and rg['fit_twice']
        inner=cr['fast']
        assert len(inner)==(5 if label=='full' else 3)
        assert sum(j['count'][1]for j in inner)==a and all(sum(j['count'])==a and j['overlap']==0 for j in inner)
        assert len({q['heads']for q in inner})==len(inner)
        receipts.append(dict(label=label,base_fit=plain['fits'][label],gfit=hashset['gfit'],credit=hashset['credit'],ridge=hashset['ridge'],
            previous_61=rec['ref61_equal'],features_design=z['design'],fast_inner_record=digest(inner),context_inner_record=gp['nested']))
        totals.append(dict(label=label,A=a,C=c,T=t,calculation_pool=rec['used'],core=source['gold'],
            auxiliary=sum(source['sources'].values())-a,generated_retained=source['retained'],unverified_removed=rec['rejected'],
            donor_crossings=source['crossings'],candidates=rec['candidates'],candidate_positives=rec['positive'],
            inner_folds=len(inner),inner_crossings=sum(j['overlap']for j in inner),fit_sha=rec['fit_rows'],calibration_sha=rec['cal_rows'],test_sha=rec['test_rows']))
        info.append(dict(label=label,seven_parts_canonical=rec['model'],base_z=rec['exported'],four_parts_canonical=rec['activated'],
            **rec['part'],gfit_weights=gp['model'],gfit_active=gp['active'],credit_weights=cr['weights'],ridge_weights=rg['weights']))
    assert all(len(set(r[k]for r in info))==11 for k in ('base_z','seven_parts_canonical','gfit_weights','credit_weights','ridge_weights'))
    for start in [0,5]:
        by=totals[start:start+5]
        assert [sum(y[k] for y in by)for k in ('A','C','T')]==[1653,551,551]
        for i,z in enumerate(by):assert z['calibration_sha']==by[(i+1)%5]['test_sha']
    return info,totals,receipts
def create():
    info,totals,receipts=compile_evidence()
    target=O/'training'
    files={n:save(target/n,table(y))for n,y in [('weights.csv',info),('datasets.csv',totals),('receipts.csv',receipts)]}
    doc=dict(registered=REG,script=sha(SCRIPT),utilities=sha(D/'evidence65.py'),files=files,canonical_full=info[-1],training=totals[-1],
      fits=11,base_heads=77,stored_heads=44,saved_weights=5*11,inner_folds=sum(a['inner_folds']for a in totals),
      gold_only_rows=551,borrowed_historical_predictions=False,reconstructed_historical_parameters=False,held=False)
    print('Checked',len(totals),'training configurations',doc['inner_folds'],'inner folds',save(target/'verified.json',encoded(doc)+b'\n'))
if __name__=='__main__':
    assert len(sys.argv)==1
    create()
