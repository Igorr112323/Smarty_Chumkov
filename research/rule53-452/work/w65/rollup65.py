"""Close an immutable prefix of registered open studies. Selection uses only C."""
from assess65 import *
from collections import OrderedDict
import datetime
CURRENT=Path(__file__).resolve()
RPLAY=U/'refplay/complete.json'
PRIOR='d3474aef8d435c93a0b0e723c27b2a38b0c5073808bbe970d478ddd9fd892ad7'
def validate_sums(methods):
    for name,by in methods.items():
        assert set(by)==set(s+'.'+t for s in SCHEMES for t in ('C','T'))
        for cp,item in by.items():
            assert len(item['folds'])==5 and item['pairs']==551
            assert [x['total'] for x in item['details']]==item['folds']
            assert list(map(sum,zip(*item['folds'],strict=True)))==item['total']
            for x in [item]+item['details']:
                assert x['accept']==common_gate(x['total']) and x['type_denominator']==x['total'][8]
            y=item['total']
            assert all(y[j]+y[j+2]==213 for j in (0,4,8))
            assert y[12]+y[14]==7498 and y[13]+y[15]==13338 and y[16]+y[18]==195 and y[17]+y[19]==356
            assert y[20]+y[22]==412 and y[21]+y[23]==5342
def verify_series(family,run,baseline):
    assert re.fullmatch('[a-z0-9]+',family) and re.fullmatch('[a-z0-9]+',run)
    study=U/family;d=study/run
    reg=read(study/'registration.json')
    done=read(d/'complete.json')
    start=read(d/'start.json')
    sel=read(d/'choice.json')
    assert reg['base']==sha(U/'plan.md')==PLAN and reg['registration']==sha(U/'registration.json')
    assert reg['train_only'] and reg['plan']==sha(study/'plan.md')==start['plan']
    assert start['registration']==sha(study/'registration.json')==done['registered']
    assert start['script']==done['script']==sel['script']
    assert start['stage']==sel['name']==done['method']==family and start['tag']==run==done['label']
    assert start['baseline']==sel['source']==done['source']==PRIOR and done['train_only'] and start['use_train_only']
    assert sel['no_T_used'] and done['selection']==sha(d/'choice.json')
    assert sel['order']==sha(d/'ranking.json') and sha(d/'start.json')==sel['begin']==done['start']
    assert sha(d/'menu.json')==start['menu']
    for n,h in done['files'].items():assert sha(O/family/run/n)==h
    assert done['methods']['rule53']==baseline and set(done['files'])==set(['raw.csv','summary.csv','type.csv','metrics.csv'])
    menu=read(d/'menu.json')['parameters']
    n=len(menu);assert n==start['options']
    indices=sel['fixed']
    assert sel['params']==menu[indices]
    arrays={}
    for scheme in SCHEMES:
        path=d/('C-'+scheme+'.i4')
        assert sha(path)==sel['files'][scheme]
        m=np.fromfile(path,'<i4').reshape(5,n,25)
        assert m[:,0].tolist()==baseline[scheme+'.C']['folds']
        arrays[scheme]=m
    aggregated=[arrays[scheme].sum(axis=0,dtype=np.int64).tolist()for scheme in SCHEMES]
    ordered=read(d/'ranking.json')['ordered']
    assert len(ordered)==n and sorted(z['index']for z in ordered)==list(range(n))
    previous=None
    for place,z in enumerate(ordered,1):
        i=z['index']
        key=priority([table[i]for table in aggregated],i)
        assert place==z['place'] and serialrank(key)==[z['M'],z['S'],-i]
        assert previous is None or key<previous
        previous=key
    assert ordered[0]['index']==indices
    best=priority([a[indices] for a in aggregated],indices)
    assert serialrank(best)==sel['rank']
    fixed='rule53' if indices==0 else 'rule53-'+family+'-'+str(indices)
    nested='rule53-'+family+'-nested'
    outputs=done['methods']
    validate_sums(outputs)
    for method in [fixed,nested]:
        for scheme in SCHEMES:
            splits=sel['nested'][scheme] if method==nested else [indices]*5
            assert [arrays[scheme][i,j].tolist()for i,j in enumerate(splits)]==outputs[method][scheme+'.C']['folds']
    t=datetime.datetime.fromisoformat(reg['utc'])
    assert t.tzinfo is not None
    ordering=(*best[:2],-int(t.timestamp()*1000000),best[2])
    record=dict(series=family,run=run,registration=reg['utc'],count=n,fixed=indices,method=fixed,nested=nested,
            params=sel['params'],rank=sel['rank'],nested_ids=sel['nested'],start=sha(d/'start.json'),
            plan=reg['plan'],entry=sha(study/'registration.json'),choice=sha(d/'choice.json'),closed=sha(d/'complete.json'),
            script=done['script'],tables=done['files'],unique=[len({tuple(k) for k in z}) for z in aggregated])
    return ordering,record,outputs
def main(destination,*series):
    assert re.fullmatch('[a-z][a-z0-9]+',destination) and series and len(set(series))==len(series)
    out=O/destination
    assert sha(RPLAY)==PRIOR
    base=read(RPLAY)
    for path,h in base['files'].items():assert sha(O/'baseline'/path)==h
    initial=base['methods'];validate_sums(initial)
    anchor=initial['ref61-rule53']
    start=once(U/'checkpoints'/destination/'start.json',dict(utc=now(),script=sha(CURRENT),series=series,
               rules=sha(U/'plan.md'),selection='rank63 M, S on both C only, then earlier registration and index',baseline=PRIOR))
    methods=dict(initial);orders=[];catalog={}
    for name in series:
        fam,version=name.split('/')
        key,entry,programs=verify_series(fam,version,anchor)
        assert fam not in catalog
        catalog[fam]=entry
        orders.append((key,fam))
        for method,x in programs.items():
            if method=='rule53':continue
            assert method not in methods
            methods[method]=x
        print('C',fam,entry['fixed'],entry['count'],entry['unique'],entry['rank'][0][:2],flush=True)
    order=[fam for _,fam in sorted(orders,reverse=True)]
    winner=catalog[order[0]]
    proof=dict(utc=now(),start=start,registered_in_order=catalog,ordered=order,best=winner['method'],decision='C_only',
          baseline=base['files'],variants=sum(d['count'] for d in catalog.values()),methods=len(methods))
    out.mkdir()
    metadata=save_bytes(out/'selection.json',jbytes(proof)+b'\n')
    files=tables(methods,out)
    records=dict(utc=now(),selection=metadata,files=files,script=sha(CURRENT),preflight=start,training_data_only=True,
                 external_confirmation=False,best=winner['method'],rank_verified=proof['variants'])
    print('Summary',order,winner['method'],save_bytes(out/'proof.json',jbytes(records)+b'\n'),flush=True)
if __name__=='__main__':main(*sys.argv[1:])
