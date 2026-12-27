"""Independent warm-development comparison after parity, before final M7/speed. No parameter search."""
from engine63 import *
import delivery63,engine263,equivalence63,hotworker63,statistics,time
from datetime import datetime
CLOCK=CODE/'armtime63.py'
BENCH=FUNCTION/'engineering'
STAGES=('base','E1','E2')
PROVE=BENCH/'equivalence.json'
RACES=BENCH/'comparison.json'
def prepare():
    it,_,_=selected()
    if PROVE.exists():
        result=read(PROVE)
        assert result['frozen']==sha(LOCKED)
        return result
    assert plan('runtime')==XR
    print('engineering validation',it['name'],now(),flush=True)
    packages={'base':it['sha256']}
    for v in STAGES[1:]:
        if v=='E1':details=compile_pair(it)
        else:details=engine263.make(it)
        packages[v]=details['sha256']
    refs={}
    for v in STAGES[1:]:
        phases=equivalence63.selected_train(['base',v])
        pins={}
        for name,r in zip(('generated','train'),phases,strict=True):
            path=equivalence63.PROOF/it['name']/name/('agreement-'+v+'.json')
            assert r==read(path)
            label='test' if name=='generated' else 'full-plus-20-fold-applications'
            assert all(row['archive']==packages[k.split('-')[-1]] for k,row in r['checks'].items())
            pins[name]=dict(scope=label,proof=sha(path),all_same=r['same'],count=r['sizes'][v])
        refs[v]=dict(pins=pins,equivalent=all(i['all_same'] for i in pins.values()))
    return lock(PROVE,dict(utc=now(),frozen=sha(LOCKED),plan=XR,primary=it['name'],packages=packages,
         code=sha(Path(__file__)),runtime=sha(CODE/'engine63.py'),alternate=sha(CODE/'engine263.py'),
         compare=sha(CODE/'equivalence63.py'),worker=sha(CODE/'eqworker63.py'),arms=refs))
def generators():
    tree=ast.parse((CODE/'engworker63.py').read_text('utf8'))
    gen=next(z for z in ast.walk(tree) if isinstance(z,ast.FunctionDef) and z.name=='text')
    ns={}
    exec(compile(ast.Module([gen],[]),'<make-dev>', 'exec'),ns)
    text=ns['text']
    yield 'identical',text(1017,0),text(1025,0)
    yield 'changes',text(1017,0),text(1025,1)
    yield from hotworker63.series()[:4]
def trial(it,name,key,a,d,location_key,run):
    path=BENCH/'measurements'/(name+'-'+key+'.json')
    checked=proof(it,key)
    fixed=dict(sha=checked['sha256'],trial=location_key,input=digest([a,d]),version=key,method=it['name'],
               start=run,program=sha(CLOCK),case=name)
    if path.is_file():return registered(path,fixed)
    begin=path.with_suffix('.started.json')
    if begin.exists():raise RuntimeError('no second timing attempt on '+str(begin))
    lock(begin,dict(fixed,utc=now()))
    folder=location(it,key)[1]
    command=[os.environ['PY10'],'-I','-B','-S','-X','utf8',str(CLOCK)]
    t0=time.perf_counter_ns()
    r=subprocess.run(command,cwd=folder,input=jbytes([a,d]),capture_output=True,env=env_clean(),timeout=240)
    ns=time.perf_counter_ns()-t0
    if r.returncode:raise RuntimeError(r.stderr.decode('utf8','replace')[-580:])
    resp=json.loads(r.stdout)
    assert len(resp['warm_ns'])==5 and min(resp['warm_ns'])>0
    assert resp['worker']=='3.10.11' and resp['lengths']==[len(a),len(d)]
    assert resp['method']==it['name'] and resp['median_ns']==statistics.median(resp['warm_ns'])
    rec=lock(path,dict(fixed,begin=sha(begin),wall_ns=ns,stats=resp,utc=now()))
    print(name,key,resp['cold_ns'],resp['median_ns'],now(),flush=True)
    return rec
def evaluate_trials(it,integrity,rows):
    def concise(version):
        table=[q[version]['stats'] for q in rows]
        value=sum(F(row['median_ns'],row['longest']) for row in table)
        peak=max(row['median_ns'] for row in table[1:3])
        return value,peak
    base,short=concise('base')
    choices=[]
    totals={}
    for order,v in enumerate(STAGES):
        value,worst=concise(v)
        size=proof(it,v)['bytes']
        equality=all(q['base']['stats']['answer']==q[v]['stats']['answer'] for q in rows)
        ok=v=='base' or integrity['arms'][v]['equivalent']
        qualifies=ok and equality and size<=600000 and worst<=short and 20*value<=19*base
        totals[v]=dict(rate=str(value),worst_short_median_ns=worst,relative_gain=str(1-value/base),
                       equal_dev=equality,equal_train=ok,small_enough=size<=600000,bytes=size,qualifies=qualifies)
        if qualifies:choices.append((value,size,order,v))
    return totals,min(choices)[3] if choices else 'base'
def measure():
    it,_,_=selected()
    integrity=read(PROVE)
    assert integrity['primary']==it['name'] and integrity['code']==sha(Path(__file__))
    assert integrity['frozen']==sha(LOCKED) and plan('runtime')==XR
    assert integrity['packages']=={v:proof(it,v)['sha256'] for v in STAGES}
    if RACES.is_file():
        x=read(RACES)
        assert x['proof']==sha(PROVE)
        return x
    inputs=list(generators())
    assert [(len(a),len(d)) for _,a,d in inputs]==[(1017,1025)]*2+[(1387,1387),(3561,47883),(46169,46169),(47033,5251)]
    start=BENCH/'start.json'
    lock(start,dict(utc=now(),plan=XR,code=sha(Path(__file__)),worker=sha(CLOCK),proof=sha(PROVE),
                    inputs=digest(inputs),stages=STAGES,order='rotate left after each fixture'))
    outcomes=[]
    for i,(case,a,d) in enumerate(inputs):
        parts={}
        for j in range(3):
            v=STAGES[(i+j)%3]
            parts[v]=trial(it,case,v,a,d,[i,j],sha(start))
        assert len({q['stats']['source'] for q in parts.values()})==1
        outcomes.append(parts)
    decision,version=evaluate_trials(it,integrity,outcomes)
    return lock(RACES,dict(utc=now(),start=sha(start),plan=XR,proof=sha(PROVE),rows=outcomes,
              scores=decision,version=version,primary=it['name'],program=sha(Path(__file__))))
def finalize():
    it,_,_=selected()
    selection=measure()
    v=selection['version']
    assert selection['primary']==it['name'] and v in STAGES
    cfg=proof(it,v)
    p,u=location(it,v)
    obj=lock(RELEASE,dict(utc=now(),plan=PIN,engineering_plan=XR,comparison=sha(RACES),confirmed=sha(PROVE),
         engine=v,version=it['version'],name=it['name'],archive=p.relative_to(RUN).as_posix(),
         directory=u.relative_to(RUN).as_posix(),sha256=cfg['sha256'],files=cfg['files'],
         bytes=cfg['bytes'],frozen=sha(LOCKED),original=it['sha256'],model=it['model_sha256'],
         web=it['web'],calibration=it['share_calibration'],worker=sha(WORKER),script=sha(Path(__file__)),
         validation_artifact=it['sha256'],no_new_validation=True,authorization_for_final_test=False))
    info,z,folder=runtime()
    assert obj==info
    print('runtime frozen',obj['name'],v,obj['sha256'],obj['bytes'],now(),flush=True)
    print(selection['scores'])
    return obj
if __name__=='__main__':
    if sys.argv[1:]==['prepare']:prepare()
    elif sys.argv[1:]==['measure']:finalize()
    else:raise SystemExit('Use prepare then measure, separately.')
