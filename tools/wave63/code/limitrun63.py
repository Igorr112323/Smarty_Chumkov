"""Five independent, budgeted Chromium processes on our synthetic TXT files alone."""
from fileverify63 import *
import job63 as budget
import limitcases63 as samples
HERE=RUN/'publication/memory'
ROOT=RUN.parent/'files63-01'
PY=Path(__file__)
BJS=CODE/'limitpage63.cjs'
SAMPLE=CODE/'limitcases63.py'
WORKER="""import subprocess,sys,pathlib,time
for _ in range(3000):
    if pathlib.Path('start.flag').is_file():break
    time.sleep(0.01)
else:raise RuntimeError('Launch skipped')
p=subprocess.run(sys.argv[1:],stdin=subprocess.DEVNULL,creationflags=subprocess.CREATE_NO_WINDOW)
raise SystemExit(p.returncode)
"""
PROC=4*1024**3
ALL=5*1024**3
def registration(create):
    before,prev=register(False)
    assert sha(ROOT/'complete.json')=='45252f80b55873e490a1c1948ece1205658c3951306e97a2e6bb3de11d8385c1'
    assert sha(SPEC/'observed.json')=='725f06c5258277d0e1bc31dc1f4c74d286d2b31bf0866e6148fab7486b6fe710'
    doc=dict(utc=now(),plan=sha(HERE/'plan.md'),script=PY.name,files={q.name:sha(q) for q in [PY,BJS,SAMPLE,CODE/'job63.py']},
          original=before,observation=sha(SPEC/'observed.json'),previous=sha(ROOT/'complete.json'),engine=sha(ENGINE),
          page=prev['page'],binary=sha(PRODUCT),cases=[samples.descriptor(c) for c in samples.CASES],process_cap=PROC,job_cap=ALL,
          host_timeout=360,operation_timeout=180,network='loopback Only',test_data='artificial only')
    target=HERE/'registration.json'
    assert create!=target.exists()
    lock(target,doc)
    return doc,sha(target)
@contextlib.contextmanager
def constrained(cmd,area,env):
    ct=budget.ct
    job=budget.create(None,None)
    budget.ensure(job)
    child=None
    try:
        limits=budget.Limits()
        limits.basic.flags=0x2000|0x100|0x200
        limits.process_cap=PROC
        limits.job_cap=ALL
        budget.ensure(budget.setinfo(job,9,ct.byref(limits),ct.sizeof(limits)))
        child=subprocess.Popen(cmd,cwd=area,env=env,creationflags=subprocess.CREATE_NO_WINDOW,stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE,stderr=subprocess.PIPE)
        budget.ensure(budget.add(job,int(child._handle)))
        def measure():
            info=budget.Limits()
            budget.ensure(budget.fetchinfo(job,9,ct.byref(info),ct.sizeof(info),None))
            assert info.job_cap==ALL and info.process_cap==PROC and info.basic.flags&0x2300==0x2300
            return dict(peak_committed_process=info.peak_process,peak_committed_job=info.peak_job,process_cap=info.process_cap)
        measure()
        yield child,measure
    finally:
        budget.ensure(budget.close(job))
        if child is not None:
            child.wait(timeout=36)
            for stream in (child.stdout,child.stderr):stream.close()
def probe(area,info,record,start):
    area.mkdir()
    (area/'downloads').mkdir()
    env=clean_extra(area)
    env.update(USERPROFILE=str(area),HOME=str(area),PW_DIR63=str(PW.parents[1]),WEBENGINE63=str(ENGINE),
         LOCALAPPDATA=str(area/'profile'),APPDATA=str(area/'data'),TEMP=str(area),TMP=str(area))
    name=record['name']
    config=dict(page=info['page'],**record)
    with (area/'spec.json').open('xb') as f:f.write(jbytes(config))
    for filename,flag,key in [('doc.md',False,'digest'),('answer.txt',True,'bom')]:
        p=area/filename
        with p.open('xb') as f:f.write(cases.encode(samples.text(name),flag))
        assert sha(p)==record[key]
    lock(area/'start.json',dict(utc=now(),case=name,receipt=start))
    cmd=[os.environ['PY10'],'-I','-B','-S','-X','utf8','-c',WORKER,str(NODEJS),str(BJS)]
    state=[];seen=0
    with constrained(cmd,area,env) as (child,measure):
        with (area/'start.flag').open('xb') as f:f.write(b'OK')
        stop=time.monotonic()+info['host_timeout']
        def tail():
            nonlocal seen
            path=area/'steps.txt'
            if not path.is_file():return
            raw=path.read_bytes().split(b'\n')[:-1]
            if len(raw)>seen:
                current=measure()
                state.extend(dict(step=json.loads(s),observed=current) for s in raw[seen:])
                seen=len(raw)
        while time.monotonic()<stop and child.poll() is None:
            tail();time.sleep(.12)
        tail()
        if child.poll() is None:
            status='host_limit';err=b''
        else:
            _,err=child.communicate(timeout=15)
            status='completed' if child.returncode==0 else 'error'
        peak=measure()
        result=dict(utc=now(),case=name,exit=child.returncode,status=status,peak=peak,job_cap=ALL,log=state,
            start=sha(area/'start.json'),stderr=hashlib.sha256(err).hexdigest())
        if err:
            with (area/'details.txt').open('xb') as f:f.write(err)
    assert not any(a['step']['external'] for a in state)
    for file in ['api','save']:
        p=area/(file+'.json')
        if p.exists():
            obj=read(p)
            if 'meta' in obj:
                result[file]=dict(sha=sha(p),fields=schema(obj,samples.text(name),samples.text(name),'Q-18651'),data=obj)
    result['same']='api' in result and 'save' in result and result['api']['data']==result['save']['data']
    lock(area/'finish.json',result)
    print(name,status,peak['peak_committed_process'],peak['peak_committed_job'],result['same'],
        [(s['step']['stage'],s['step'].get('reason','')) for s in state[-3:]],now(),flush=True)
    return sha(area/'finish.json')
def study(tag):
    assert re.fullmatch('memory63-[a-z0-9]{1,12}',tag)
    place=RUN.parent/tag
    info,reg=registration(False)
    assert not place.exists()
    place.mkdir()
    head=place/'start.json'
    lock(head,dict(utc=now(),tag=tag,registration=reg,binary=sha(PRODUCT)))
    links={}
    with loopback(command(PRODUCT,'exe'),place):
        assert request('GET','/',200)==PAGE
        for rec in info['cases']:
            name=rec['name']
            links[name]=probe(place/name,info,rec,sha(head))
    lock(place/'complete.json',dict(utc=now(),registration=reg,start=sha(head),results=links))
    print(sha(place/'complete.json'),now())
if __name__=='__main__':
    assert __debug__ and len(sys.argv)==2
    if sys.argv[1]=='register':print('Registered',registration(True)[1])
    else:study(sys.argv[1])
