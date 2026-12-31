"""One public confirmation and one calibration protocol. Persist aggregate evidence only."""
from qpaths64 import *
import continuity63 as c
from common62 import val_components
from common63 import unpack,mockup
import singlefixed63 as sv
import validation63 as validation
import all64
import calibration.m8_64 as calibration
FOLDER=D/'open150'
Q='Q-18651'
QPATH=V/'validation/receipts'/Q
EVIDENCE=V/'certificates/open150_previous.json'
CONTROL='zip-0.2.3+rule53'
def static():
    assert sv.REFERENCE==V/'audit/old_open_150.z'
    assert Path(calibration.__file__).resolve()==W/'calibration/m8_64.py'
    assert sha(W/'calibration/m8_64.py')=='24038866faf13bf0a7ca355e5a3f35d118f08c65ec7c9b5e9ddb702c07023265'
    assert validation.location(dict(name=Q))==QPATH
    assert all(q.is_file() and q.resolve()==q for q in [sv.REFERENCE,EVIDENCE,QPATH/'verified.json',QPATH/'answers.events'])
    assert c.CHECKPOINT==read(W/'registration.json')['predecessor_receipt']
    files=[D/'qpaths64.py',Path(__file__),W/'flow64.py',W/'review/all64.py',W/'review/interval64.py',
           W/'controls/control.json',W/'calibration/m8_64.py',W/'calibration/plan.md',W/'calibration/m8worker.py',
           W/'calibration/imaginary64.py',W/'calibration/code.json',W/'calibration/registration.json',
           ROOT/'tools/training_registry.py',ROOT/'tools/rule39.py',ROOT/'spanver/evaluate.py',
           ROOT/'tools/wave62/common62.py',ROOT/'tools/wave62/grid62.py',ROOT/'spanver/protocol_candidates.py']
    files+=[V/'code'/n for n in ('continuity63.py','funcbase63.py','validation63.py','singlefixed63.py','funcworker63.py',
         'recount63.py','common63.py','historical63.py')]
    return {p.relative_to(BASE).as_posix():sha(safe_file(p)) for p in files}
def validate(v,mat):
    n=len(mat)
    assert n==150 and len(v)==25 and v==list(audit.total(mat))
    assert v[0]+v[2]==v[4]+v[6]==v[8]+v[10]==49
    assert v[12]+v[14]==1519 and v[13]+v[15]==3445
    assert v[16]+v[18]==46 and v[17]+v[19]==104 and v[20]+v[22]==85 and v[21]+v[23]==1289
    assert all(len(row)==25 and sum(row[16:20])==1 for row in mat)
    all64.checks(v)
def old_stats(name,rows,spans,published,coords,types):
    metric=evaluate(rows,spans)
    mat=audit.matrix(rows,spans)
    v=list(map(int,audit.total(mat)))
    audit.verify_levels(metric,v)
    assert v==list(total25(metric))==list(published)
    assert coords==digest([audit.tos(p) for p in spans])
    assert 0<=types<=v[8]
    data=dict(pairs=len(rows),tokens=sum(v[12:16]),spans=sum(map(len,spans)),method=name,levels=LEVELS,total=v,
       coord_sha=coords,observations=digest(mat),type_correct=types,type_denominator=v[8],
       raw=ci.raw(v),gaps=list(ci.targets(v)),accept=common_gate(v),historical=True)
    return data,mat
def controls(rows):
    old=read(EVIDENCE)
    proof=read(W/'controls/control.json')
    assert old['coordinates']==sv.BACKUP==sha(sv.REFERENCE)
    assert old['baseline']==proof['provenance']==sha(V/'audit/baseline.json')
    assert old['components']==len(val_components(rows))
    spans=unpack(sv.REFERENCE)
    assert len(spans)==67
    for tag,key in [('zip-0.2.3','compact'),(CONTROL,'rule53'),('zip-0.3.0-D-P-25858','D-P-25858')]:
        record=old['metrics'][key]
        assert record['coords']==digest(spans[key])
        if tag in proof['historical_val_counts']:
            assert record['total']==proof['historical_val_counts'][tag]
        data,mat=old_stats(tag,rows,list(map(mockup,spans[key])),record['total'],record['coords'],record['type_correct'])
        validate(data['total'],mat)
        data.update(history=sha(EVIDENCE),coordinate_source=sv.BACKUP)
        yield tag,data,mat
    record=read(QPATH/'verified.json')
    assert record['rows']==150 and record['one_call_per_request'] and record['name']==Q
    runs=validation.records(dict(name=Q))[0]
    assert len(runs)==150
    spans=[r['spans'] for r in runs]
    data,mat=old_stats(Q,rows,spans,record['total'],record['coords'],record['metrics']['type_correct'])
    assert data['observations']==record['matrix'] and audit.type_correct(rows,spans)==(data['type_correct'],data['type_denominator'])
    validate(data['total'],mat)
    data.update(history=sha(QPATH/'verified.json'),coordinate_source=record['events'])
    yield Q,data,mat
def infer(rows,path,tag):
    run=run_process(path,tag,'complete',run_rows(rows))
    assert run['python']=='3.10.11' and run['count']==len(rows) and run['version']=='0.4.1'
    data,mat=counters(rows,run['records'],tag)
    data.update(python=run['python'],version=run['version'],one_call_per_pair=True,historical=False)
    return data,mat
def main(lockfile,h):
    cfg=qualified(lockfile,h)
    code=static()
    assert all(cfg['pinned'][k]==v for k,v in code.items())
    assert all('TECH' not in i['name'] for i in cfg['products'])
    start=begin_once(FOLDER/'start.json',dict(release=h,pin=code,items=[i['name'] for i in cfg['products']]))
    core,val,train,splits,groups,rc=c.source()
    assert rc['schemes']==read(W/'registration.json')['schemes']
    assert all(r['split']=='val' for r in val)
    clusters=val_components(val)
    metadata=dict(train=len(train),core=len(core),groups=len(groups),val=len(val),val_components=len(clusters),
       registry=rc['receipt']['training_data_sha256'],receipt=digest(rc['receipt']),no_intersection=True)
    lock(FOLDER/'registered.json',dict(utc=now(),start=start,**metadata))
    log={};vectors={};issues={}
    def fault(key,exc):
        issues[key]=type(exc).__name__
        lock(FOLDER/('error-'+key+'.json'),dict(utc=now(),start=start,exception=type(exc).__name__))
        print('Unresolved',key,type(exc).__name__,flush=True)
    for i,item in enumerate(cfg['products']):
        tag=item['name'];key=item['role']
        try:
            mark=begin_once(FOLDER/(key+'.begin.json'),dict(start=start,name=tag,archive=item['zip_sha256'],pairs=150))
            data,mat=infer(val,D/item['folder'],tag)
            validate(data['total'],mat)
            log[tag]=data;vectors[tag]=np.asarray(mat,np.int64)
            lock(FOLDER/(key+'.json'),dict(utc=now(),begin=mark,release=h,stats=data))
            print('Public confirmation',tag,data['total'],data['accept'],flush=True)
        except Exception as exc:fault(key,exc)
    try:
        prior={}
        for name,data,mat in controls(val):
            prior[name]=data;log[name]=data;vectors[name]=np.asarray(mat,np.int64)
        lock(FOLDER/'history.json',dict(utc=now(),start=start,methods=prior,reused=True))
    except Exception as exc:fault('history',exc)
    try:
        bootstrap=all64.boot({'val':vectors},clusters,['val'],[k for k in (CONTROL,Q) if k in vectors],FOLDER/'ci')
    except Exception as exc:
        fault('bootstrap',exc);bootstrap={}
    z=cfg['products'][0]
    result=calibration.confirm(train,val,BASE/z['zip'],z['zip_sha256'],lockfile,h,z['name'])
    ok=result['accepted_procedure']
    m8=dict(accepted=ok,protocol=result['protocol_passed'],extended=result['all_ci_gates'])
    if ok:
        m8.update(summary=sha(W/'calibration/confirmation/summary.json'),metrics=sha(W/'calibration/confirmation/metrics.json'))
    else:issues['M8']=result.get('failure','unverified')
    print('Calibration',m8,flush=True)
    assert qualified(lockfile,h)==cfg
    p=FOLDER/'complete.json'
    lock(p,dict(utc=now(),registration=metadata,release=h,begin=start,products=log,intervals=bootstrap,
                     completed=not issues,unresolved=issues,calibration=m8))
    print('Receipt',sha(p),'issues',issues,flush=True)
def demo(tag):
    assert re.fullmatch('tech[a-z]+[0-9]+',tag)
    path=D/'portable'/tag
    rec=read(path/'complete.json')
    model=rec['model']['name']
    assert 'TECH' in model and rec['train_only'] and rec['n_calls_per_runtime']==2204
    g,_,_,_,_,_=source_train()
    rows=g[:115]
    group=val_components(rows)
    before=static()
    data,mat=infer(rows,path/'package',model)
    assert len(mat)==len(rows)
    all64.checks(data['total'])
    f=D/('mock-'+tag)
    pin=begin_once(f/'start.json',dict(mode='training-pipeline-only',scope=len(rows),code=before))
    shell=old_stats('orig',rows,list(map(mockup,[[] for _ in rows])),
       total25(evaluate(rows,[[] for _ in rows])),digest([[] for _ in rows]),0)
    totals={'unscored':np.asarray(mat,np.int64),'empty':np.asarray(shell[1],np.int64)}
    hashes=all64.boot({'train':totals},group,['train'],['empty'],f/'ci')
    assert before==static()
    lock(f/'result.json',dict(utc=now(),start=pin,hashes=hashes,validation_read=False,train_only=True,measurement=False))
    print('Driver available, train only',len(group),len(before),hashes)
if __name__=='__main__':
    if len(sys.argv)==3 and sys.argv[1]=='dry':demo(sys.argv[2])
    else:
        assert len(sys.argv)==4 and sys.argv[1]=='confirm' and __debug__
        main(Path(sys.argv[2]),sys.argv[3])
