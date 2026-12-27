"""Same isolated worker and recovery protocol with the Unicode repair applied before the public comparison."""
from common63 import *
from compat63 import catalog,unpacked,archive
import subprocess
import recount63
import msvcrt
from contextlib import contextmanager
MEASUREMENT='2f4631ffa16f6c108f85f3d4ddfb5a75b05666236a3c70e4ce9bd7ad6843eb2b'
WORKER=CODE/'valworker63.py'
BACKUP='807a64bd58c20e776b9e36b036070df7d93b4210c8798f9cb285ea1740133d2f'
REFERENCE=RUN/'audit/old_open_150.z'
TEST=RUN/'synthetic_recovery_fixed'
@contextmanager
def acquire(folder):
    folder.mkdir(exist_ok=True,parents=True)
    guard=folder/'guard.bin'
    with guard.open('a+b') as f:
        if not f.tell():f.write(b'1');f.flush()
        f.seek(0)
        msvcrt.locking(f.fileno(),msvcrt.LK_NBLCK,1)
        try:yield
        finally:
            f.seek(0)
            msvcrt.locking(f.fileno(),msvcrt.LK_UNLCK,1)
def isolated(item,request,dest,mode=''):
    root=unpacked(item)
    assert dest.is_absolute() and root.is_absolute() and mode in ('','simulate')
    if mode:assert TEST in dest.parents
    cmd=[os.environ['PY10'],'-I','-B','-S','-X','utf8',str(WORKER),item['name'],str(dest)]
    if mode:cmd.append(mode)
    options={'TEMP','TMP','TMPDIR','WINDIR','SYSTEMROOT','COMSPEC','NUMBER_OF_PROCESSORS','PROCESSOR_ARCHITECTURE'}
    env={k:v for k,v in os.environ.items() if k.upper() in options}
    env['PATH']=str(Path(os.environ['PY10']).parent)+os.pathsep+os.path.join(os.environ['SystemRoot'],'System32')
    assert sha(archive(item))==item['sha256']
    job=subprocess.run(cmd,input=request,env=env,cwd=root,capture_output=True,timeout=1200)
    if job.returncode:
        # Never dump data-bearing tracebacks into a remote report.
        message=job.stderr.decode('utf8','replace').splitlines()
        reason=message[-1].split(':')[0] if message else str(job.returncode)
        rows=[s.strip() for s in message if s.strip().startswith('File ')]
        raise RuntimeError((item['name'],reason,rows[-5:]))
    return json.loads(job.stdout)
def records(log,n):
    lines=log.read_bytes().splitlines()
    assert len(lines)==n*3
    data=[];times=[];errs=[]
    for j in range(n):
        a,b,c=map(json.loads,lines[j*3:j*3+3])
        assert a==['begin'] and b[0]=='record' and c[0]=='features'
        assert len(c[1])==6 and max(c[1])<1.e-9
        data.append(b[1]);times.append(b[2]);errs.append(c[1])
    return data,times,errs
def stable(r):
    return dict(r,meta={k:v for k,v in r['meta'].items() if k!='elapsed_ms'})
def exercise():
    assert plan('measurement')==MEASUREMENT
    # Artificial pairs only. Reuse the ordinary preflight fixture generator.
    import ast
    tree=ast.parse((CODE/'technical63.py').read_text('utf8'))
    fixture=[v for v in tree.body if isinstance(v,ast.FunctionDef) and v.name=='pairs']
    assert len(fixture)==1
    ns={}
    exec(compile(ast.Module(body=fixture,type_ignores=[]),'<pairs>','exec'),ns)
    payload=jbytes(ns['pairs']())
    item=catalog('AE')[0]
    with acquire(TEST):
        path=TEST/'exercise.json'
        pin=dict(item=item['name'],plan=MEASUREMENT,worker=sha(WORKER),driver=sha(Path(__file__)),archive=item['sha256'])
        if path.is_file():
            old=read(path)
            assert all(old[k]==v for k,v in pin.items())
            return old
        done=TEST/'partial.events'
        if not done.exists():done.touch(exist_ok=False)
        calls=[]
        if not done.stat().st_size:
            trial=isolated(item,payload,done,'simulate')
            assert trial['calls']==2
            calls.append(trial['calls'])
        assert len(done.read_bytes().splitlines())==5
        follow=isolated(item,payload,done)
        assert follow['calls']==10 and follow['existing']==1
        calls.append(follow['calls'])
        final=isolated(item,payload,done)
        assert final['calls']==0
        calls.append(0)
        runs,times,errs=records(done,12)
        values=hashlib.sha256()
        for v in runs:values.update(jbytes(stable(v)))
        expected=read(TEST.parent/'preflight'/item['stage']/(item['name']+'.json'))['measurements'][0]
        assert expected['response']==values.hexdigest()
        return lock(path,dict(pin,utc=now(),calls=calls,sha=sha(done),recovered=values.hexdigest(),worker_version=final['worker']))
if __name__=='__main__':print(exercise())
