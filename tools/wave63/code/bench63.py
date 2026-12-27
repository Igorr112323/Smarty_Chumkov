"""One fixed set of performance trials. Does not choose the detector or the build."""
from ops63 import *
from job63 import timed
import bench62,bench_worker62 as earlier,statistics,re
TIMING=OP/'timing'
ORIGINAL=ROOT/'tools/wave62/bench_worker62.py'
EXT=CODE/'benchalt63.py'
CONTROL='D-P-25858'
PINS={
 'tools/benchmark_protocol.py':'75a075d1bb730ca59fdcbf2209e14a3f7df468796195902bc9b5e3d394a66e61',
 'tools/wave62/bench62.py':'cf7a27e583596e659698693582feeb3a1a7954a09e857c35d6974000d1be1b2d',
 'tools/wave62/bench_worker62.py':'f3b75ad80e8e215e6924545156929818cbeb913603f401a5c83e5a932c09dff2',
 'tools/rule53.py':'96422483768fdfbffafbfcecb8326ee8bcf5f8ba198da6b8f737e18e476d09ec'}
VARIANTS=('compact310','compact312','prior030','rule53','lexical','model')
def pin():
    assert plan('operations')==OPS
    assert all(sha(ROOT/path)==value for path,value in PINS.items())
    assert Path(earlier.__file__).resolve()==ORIGINAL
    return dict(pins=PINS,extra=sha(EXT),job=sha(CODE/'job63.py'),program=sha(Path(__file__)),ops=sha(CODE/'ops63.py'))
def cases(arm):
    for mode in ['protocol','varied']:
        if arm in ('model','lexical') and mode=='varied':continue
        for i,(label,na,nd,lim,legacy) in enumerate(bench62.scenarios(mode)):
            if arm in ('model','lexical') and i==6:continue
            limit=bench62.baseline.SESSION_LIMITS[max(na,nd)]
            if mode=='protocol':assert lim==limit
            yield dict(scenario=label,kind=mode,answer_chars=na,document_chars=nd,limit=limit,
                       internal=legacy,section9=(mode=='protocol' and i<6))
def pair(row):
    a,d=row['answer_chars'],row['document_chars']
    if row['kind']=='protocol':
        fixture=earlier.fixture_functions()
        return fixture(a),fixture(d)
    return earlier.varied(a,True),earlier.varied(d,False)
def command(arm,row,interpreter,optional):
    a,d=str(row['answer_chars']),str(row['document_chars'])
    args=[interpreter,'-I','-B','-S','-X','utf8']
    if arm in ('compact310','compact312','prior030'):return args+[str(ORIGINAL),a,d,row['kind']]
    command=args+[str(EXT),str(ROOT),a,d,row['kind'],arm]
    if arm=='model':command.extend(map(str,optional[:2]))
    return command
def trial(directory,proof,row,folder,optional,preview=False):
    arm=proof['arm']
    p=directory/(row['scenario']+'.json')
    begin=p.with_suffix('.begin.json')
    fixed=dict(data=proof,case=row)
    if not preview and p.exists():
        return registered(p,dict(fixed,begin=sha(begin)))
    a,d=pair(row)
    expected=[hashlib.sha256(x.encode()).hexdigest() for x in [a,d]]
    assert (len(a),len(d))==(row['answer_chars'],row['document_chars'])
    del a,d
    if preview:started=None
    else:started=new_marker(begin,dict(fixed,utc=now(),input=expected))
    interpreter=os.environ['PY10'] if proof['python']=='3.10.11' else sys.executable
    cmd=command(arm,row,interpreter,optional)
    env=clean_extra(directory) if arm=='model' else env_clean()
    out,err,detail=timed(cmd,folder,env,timeout=220)
    record=dict(fixed,begin=started,utc=now(),process=detail,input=expected,complete=detail['status']=='measured',
                warm_pass=False,cold_pass=False,legacy_pass=False)
    if err:
        record['stderr_hash']=hashlib.sha256(err).hexdigest()
        if not record['complete']:record['stderr_end']=err.decode('utf-8','replace')[-460:]
    if record['complete']:
        try:
            x=json.loads(out)
            assert x['version'].split()[0]==proof['python']
            assert x['method']==proof['method']
            assert [x['answer_sha256'],x['document_sha256']]==expected
            length=max(row['answer_chars'],row['document_chars'])
            assert x['runs']==len(x['samples_seconds'])==(1 if length==2_000_000 else 5)
            assert min(x['samples_seconds'])>0 and x['cold_seconds']>0
            assert statistics.median(x['samples_seconds'])==x['median_seconds']
            assert max(x['samples_seconds'])==x['max_seconds']
            for key,field,limit in [('cold','cold_seconds','limit'),('warm','max_seconds','limit'),('legacy','max_seconds','internal')]:
                value=x[field]
                bound=row[limit]
                record[key+'_pass']=None if bound is None else value<=bound
                if key!='legacy':record[key+'_per_k']=value/(length/1000)
            record['stats']=x
        except Exception as e:
            record.update(complete=False,validation_issue=type(e).__name__,output_hash=hashlib.sha256(out).hexdigest(),
                          cold_pass=False,warm_pass=False,legacy_pass=False)
            if preview:raise
    if preview:
        assert record['complete'],record
        return record
    print(arm,row['scenario'],detail['status'],record.get('stats',{}).get('cold_seconds'),
        record.get('stats',{}).get('max_seconds'),record['warm_pass'],now(),flush=True)
    return lock(p,record)
def series(arm,source,info,z,folder,optional):
    if arm in ('prior030','rule53'):
        z,folder=previous('030' if arm=='prior030' else '023')
    py='3.10.11' if arm in ('compact310','prior030','rule53') else '3.12.14'
    directory=TIMING/arm
    directory.mkdir(exist_ok=True,parents=True)
    proof=dict(arm=arm,method=info['name'] if arm.startswith('compact') else CONTROL if arm=='prior030' else arm,
        python=py,zip=sha(z),session=source)
    rows=list(cases(arm))
    assert len(rows)==(6 if arm in ('model','lexical') else 11)
    measured=[trial(directory,proof,row,folder,optional) for row in rows]
    groups={}
    for label,group in [('all',measured),('protocol6',[x for x in measured if x['case']['section9']]),
                        ('extra',[x for x in measured if not x['case']['section9']])]:
        if not group:continue
        summary=dict(count=len(group),completed=sum(x['complete'] for x in group))
        for key in ['warm','cold','legacy']:
            eligible=[x for x in group if x['case']['internal' if key=='legacy' else 'limit'] is not None]
            passes=sum(x['complete'] and x[key+'_pass'] is True for x in eligible)
            summary[key]=dict(passed=passes,total=len(eligible),all=passes==len(eligible) if eligible else None)
        groups[label]=summary
    return lock(directory/'outcome.json',dict(utc=now(),data=proof,results=measured,groups=groups))
def perform():
    proof,info,z,folder=identity('bench63')
    begin=TIMING/'session.json'
    fixed=dict(proof,arms=list(VARIANTS),pinned=pin(),cases={k:list(cases(k)) for k in VARIANTS},cap=8*1024**3,
            timeout=220,serial=True,optional=sha(RUN/'optional/files.json'))
    if not begin.exists():lock(begin,dict(fixed,machine=machine()))
    registered(begin,fixed)
    outcomes={}
    for arm in VARIANTS:
        optional=deploy_optional() if arm=='model' else ()
        outcomes[arm]=series(arm,sha(begin),info,z,folder,optional)
    hashes={}
    for result in outcomes.values():
        for q in result['results']:
            name=q['case']['scenario']
            assert hashes.setdefault(name,q['input'])==q['input']
    assert len(hashes)==11
    lock(TIMING/'complete.json',dict(utc=now(),origin=sha(begin),checksums=hashes,
         reports={arm:sha(TIMING/arm/'outcome.json') for arm in VARIANTS},summary={k:v['groups'] for k,v in outcomes.items()}))
    print('TIMING',sum(len(r['results']) for r in outcomes.values()),'cases',now(),flush=True)
def dry():
    pin()
    from compat63 import catalog
    it=catalog('AG')[0]
    d=OP/'dry-bench'
    d.mkdir(parents=True,exist_ok=True)
    for arm in VARIANTS:
        if arm in ('prior030','rule53'):
            z,folder=previous('030' if arm=='prior030' else '023')
        else:z,folder=archive(it),unpacked(it)
        py='3.10.11' if arm in ('compact310','prior030','rule53') else '3.12.14'
        proof=dict(arm=arm,method=it['name'] if arm.startswith('compact') else CONTROL if arm=='prior030' else arm,python=py)
        row=dict(scenario='dry',kind='varied',limit=None,internal=None,section9=False,answer_chars=147,document_chars=239)
        options=deploy_optional() if arm=='model' else ()
        assert trial(d,proof,row,folder,options,preview=True)['complete']
        print('dry',arm,'ok',flush=True)
if __name__=='__main__':
    if sys.argv[1:]==['dry']:dry()
    elif sys.argv[1:]==['run']:perform()
    else:raise SystemExit('Choose dry or run')
