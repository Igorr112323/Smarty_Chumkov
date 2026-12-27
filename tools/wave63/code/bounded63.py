"""Bound only our own process group. No access to the training registry or any evaluation corpus."""
from pathlib import Path
import sys,os,json,subprocess,hashlib,time
sys.path.insert(0,str(Path(__file__).resolve().parent))
import job63 as j
import ctypes as ct
cpus=j.winfun('GetProcessAffinityMask',j.BOOL,j.HANDLE,ct.POINTER(j.SIZE),ct.POINTER(j.SIZE))
own=j.winfun('GetCurrentProcess',j.HANDLE)
def affinity():
    mask=j.SIZE();system=j.SIZE()
    j.ensure(cpus(own(),ct.byref(mask),ct.byref(system)))
    if mask.value.bit_count()<2:raise RuntimeError('Need two available logical processors')
    return mask.value
if __name__=='__main__' and sys.argv[1:2]==['child']:
    # Wait until the parent has attached this launcher to a private bounded Windows job.
    assert sys.stdin.buffer.readline()==b'launch\n'
    assert affinity()==int(sys.argv[2]) and affinity().bit_count()==2
    print('mask',affinity(),flush=True)
    result=subprocess.run(sys.argv[3:],stdin=subprocess.DEVNULL,creationflags=subprocess.CREATE_NO_WINDOW)
    raise SystemExit(result.returncode)
from job63 import create,setinfo,add,close,fetchinfo,ensure,Limits
from service63 import schema,command,clean_extra,new_marker,sha,now,read,digest,RUN,CODE,identity,on_disk
PLAN='ec24c390b7fcf3e0d7fe7919f427c76da645c15caea921681b177d4f28fcdad8'
HOME=RUN/'publication/resources'
CAP=2_000_000_000
LIMIT=240
POINTS=((1291,32199),(2386,52431),(187433,250393),(1907,1982465),(1999907,1994021))
def clip(x):
    a=x&-x
    y=x^a
    return a|(y&-y)
def trial(args,scratch):
    assert scratch.is_dir() and scratch.drive.upper()=='F:' and scratch.resolve().is_relative_to(HOME)
    mode=clip(affinity())
    cap=Limits()
    cap.basic.flags=0x2000|0x10|0x200
    cap.basic.affinity=mode
    cap.job_cap=CAP
    h=create(None,None)
    ensure(h)
    proc=None;started=False
    try:
        ensure(setinfo(h,9,ct.byref(cap),ct.sizeof(cap)))
        def stats():
            observed=Limits()
            ensure(fetchinfo(h,9,ct.byref(observed),ct.sizeof(observed),None))
            # This Windows host rounds down to the nearest 4096-byte page. Keep the requested cap unchanged.
            assert observed.job_cap==CAP//4096*4096 and observed.basic.affinity==mode
            assert (observed.basic.flags&cap.basic.flags)==cap.basic.flags and mode.bit_count()==2
            return dict(cap=observed.job_cap,affinity=mode,peak=observed.peak_job,one=observed.peak_process)
        stats()
        wrapped=[os.environ['PY10'],'-I','-B','-S','-X','utf8',str(Path(__file__).resolve()),'child',str(mode),*args]
        context=clean_extra(scratch)
        t=time.monotonic_ns()
        proc=subprocess.Popen(wrapped,cwd=scratch,env=context,stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,
                               creationflags=subprocess.CREATE_NO_WINDOW)
        ensure(add(h,int(proc._handle)))
        started=True
        stdout=stderr=b''
        try:
            stdout,stderr=proc.communicate(input=b'launch\n',timeout=LIMIT)
            status='finished'
        except subprocess.TimeoutExpired:
            status='timeout'
        elapsed=time.monotonic_ns()-t
        leader,_,data=stdout.partition(b'\n')
        meta=dict(status=status,exit=proc.returncode,mask_observed=leader.strip()==('mask '+str(mode)).encode(),
                  elapsed_ns=elapsed,stderr_sha=hashlib.sha256(stderr).hexdigest(),stderr_bytes=len(stderr),**stats())
        return data,meta
    finally:
        ensure(close(h))
        if proc is not None:
            if not started:proc.stdin.close()
            proc.wait(timeout=45)
            for stream in (proc.stdin,proc.stdout,proc.stderr):
                if not stream.closed:stream.close()
def phrase(i,tag):
    district=['центральном','северном','южном','западном','восточном','новом','старом'][i%7]
    place=['в среду','по пятницам','во вторник','по выходным','в четверг'][(i+tag)%5]
    stamp=['📖','№','Е\u0308лка','ℓ','план'][i%5]
    year=2024+(i//4)%7
    number=(i*793+tag*21)%12001
    br=['\n','\n\n','\t','\u00a0',' '][i%5]
    return f'{stamp} В {district} читальном зале в {year} году зарегистрировали {number} заявок. Библиотека работает {place}.{br}'
def generate(n,tag):
    buf=[];length=0;i=0
    while length<n:
        s=phrase(i,tag)
        buf.append(s)
        i+=1;length+=len(s)
    raw=''.join(buf)[:n]
    value=raw[:-1]+'!'
    assert len(value)==n and value.strip()==value and '\r' not in value
    return value
def inspect(folder,mode,prefix,case,answer,document):
    scratch=prefix/mode
    scratch.mkdir()
    ap=on_disk(scratch,'Ответ.txt',answer.encode('utf-8-sig'))
    dp=on_disk(scratch,'Текст.txt',document.encode('utf8'))
    args=[*command(folder,mode),'verify','--answer-file',str(ap),'--document-file',str(dp),'--json']
    data,meta=trial(args,scratch)
    record=dict(mode=mode,case=case,answer_chars=len(answer),document_chars=len(document),
       a=sha(ap),d=sha(dp),**meta,tokens=None,spans=None,output=None,valid=False,issue=None)
    if meta['status']=='finished' and meta['exit']==0 and meta['mask_observed']:
        try:
            response=json.loads(data)
            checksum=schema(response,answer,document,'Q-18651')
            record.update(valid=0<meta['one']<=meta['peak']<=CAP,output=checksum,tokens=response['meta']['tokens'],spans=len(response['spans']))
        except (AssertionError,ValueError,TypeError,KeyError,AttributeError,IndexError) as ex:
            record['issue']=type(ex).__name__
    else:record['issue']='execution'
    return record
def run():
    assert __debug__ and Path(os.environ['TEMP']).drive.upper()=='F:'
    assert sys.argv[1:] in (['selftest'],['run'])
    probe=sys.argv[1]=='selftest'
    prereg=read(HOME/'registration.json')
    assert prereg['plan']==sha(HOME/'plan.md')==PLAN
    assert prereg['freeze']==sha(RUN/'frozen.json')
    assert prereg['identity']==sha(RUN/'function/operations/identity.json')
    info=read(RUN/'function/operations/identity.json')
    _,_,z,root=identity('service63')
    kit=Path(os.environ['KIT63'])
    exe=kit/'runtime/spanver-0.4.0.exe'
    assert info['exe']==sha(exe) and info['zip']==sha(z)==sha(kit/'runtime/spanver-0.4.0.zip')
    assert info['method']=='Q-18651' and info['engine']=='E2'
    import tempfile
    dest=Path(tempfile.mkdtemp(dir=HOME,prefix='setup-')) if probe else HOME/'observations'
    if not probe:dest.mkdir()
    sizes=[(179,517)] if probe else list(POINTS)
    if probe:
        args=[os.environ['PY10'],'-I','-B','-S','-X','utf8','-c','print(101)']
        data,stats=trial(args,dest)
        print(stats,flush=True)
        assert data.strip()==b'101' and stats['exit']==0 and stats['mask_observed']
    begin=dict(utc=now(),plan=PLAN,identity=prereg['identity'],script=sha(Path(__file__)),registration=sha(HOME/'registration.json'),
           service=sha(CODE/'service63.py'),job=sha(CODE/'job63.py'),cpu=clip(affinity()),bytes=CAP,time_limit=LIMIT,
           zip=info['zip'],exe=info['exe'],py10=sha(Path(os.environ['PY10'])),test=probe,cases=sizes)
    initial=new_marker(dest/'start.json',begin)
    outputs=[]
    for i,(a,d) in enumerate(sizes):
        prefix=dest/('case'+str(i));prefix.mkdir()
        answer=generate(a,1);document=generate(d,0)
        summaries=[]
        for mode,folder in [('zip310',root),('exe',exe)]:
            path=prefix/(mode+'.json')
            header=new_marker(path.with_suffix('.start.json'),dict(utc=now(),initial=initial,index=i,mode=mode,sizes=(a,d)))
            record=inspect(folder,mode,prefix,i,answer,document)
            record.update(start=header,utc=now())
            new_marker(path,record)
            summaries.append(record)
            print('Bounded',i,mode,record['status'],record['valid'],record['peak'],record['issue'],now(),flush=True)
        check=all(m['valid'] for m in summaries) and summaries[0]['output']==summaries[1]['output']
        outputs.append(dict(results=summaries,success=check))
    new_marker(dest/'completed.json',dict(utc=now(),start=initial,trials=outputs,all_pass=all(x['success'] for x in outputs)))
    if probe:assert all(x['success'] for x in outputs)
    print('Groups',len(outputs),'passed',sum(x['success'] for x in outputs),flush=True)
if __name__=='__main__':run()
