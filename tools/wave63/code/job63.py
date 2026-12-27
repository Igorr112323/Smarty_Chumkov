"""Windows resource limit for our child process and its own descendants only."""
import ctypes as ct
from ctypes import wintypes as wt
import os,sys,subprocess,time
from contextlib import contextmanager
from pathlib import Path
assert os.name=='nt' and ct.sizeof(ct.c_void_p)==8
kernel=ct.WinDLL('kernel32',use_last_error=True)
def winfun(name,result,*argtypes):
    fn=getattr(kernel,name)
    fn.argtypes=argtypes
    fn.restype=result
    return fn
HANDLE=wt.HANDLE
BOOL=wt.BOOL
UINT=wt.DWORD
SIZE=ct.c_size_t
LL=ct.c_longlong
POINTER=ct.c_void_p
class Basic(ct.Structure):
    _fields_=[('process_time',LL),('job_time',LL),('flags',UINT),('min_set',SIZE),('max_set',SIZE),
               ('max_processes',UINT),('affinity',SIZE),('priority',UINT),('schedule',UINT)]
class Limits(ct.Structure):
    _fields_=[('basic',Basic),('io',ct.c_ulonglong*6),('process_cap',SIZE),('job_cap',SIZE),
              ('peak_process',SIZE),('peak_job',SIZE)]
create=winfun('CreateJobObjectW',HANDLE,POINTER,wt.LPCWSTR)
setinfo=winfun('SetInformationJobObject',BOOL,HANDLE,UINT,POINTER,UINT)
fetchinfo=winfun('QueryInformationJobObject',BOOL,HANDLE,UINT,POINTER,UINT,POINTER)
add=winfun('AssignProcessToJobObject',BOOL,HANDLE,HANDLE)
close=winfun('CloseHandle',BOOL,HANDLE)
def ensure(ok):
    if not ok:raise ct.WinError(ct.get_last_error())
def waitchild():
    # Small local launcher used only for a long-lived loopback server.
    # Start the actual executable once the controller owns our new job.
    assert sys.stdin.buffer.readline()==b'begin\n'
    result=subprocess.run(sys.argv[2:],stdin=subprocess.DEVNULL,creationflags=subprocess.CREATE_NO_WINDOW)
    raise SystemExit(result.returncode)
if __name__=='__main__' and sys.argv[1:2]==['--loopback']:waitchild()
@contextmanager
def owned(args,folder,env,*,cap=0,serve=False):
    assert ct.sizeof(Limits)==144
    h=create(None,None)
    ensure(h)
    proc=None
    try:
        limits=Limits()
        limits.basic.flags=0x2000 # JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE
        if cap:
            limits.basic.flags|=0x100 # JOB_OBJECT_LIMIT_PROCESS_MEMORY
            limits.process_cap=int(cap)
        ensure(setinfo(h,9,ct.byref(limits),ct.sizeof(limits)))
        if serve:args=[os.environ['PY10'],'-I','-B','-S','-X','utf8',str(Path(__file__).resolve()),'--loopback',*args]
        proc=subprocess.Popen(args,cwd=folder,env=env,creationflags=subprocess.CREATE_NO_WINDOW,
                 stdin=(subprocess.PIPE if serve else subprocess.DEVNULL),stdout=subprocess.PIPE,stderr=subprocess.PIPE)
        try:ensure(add(h,int(proc._handle)))
        except Exception:
            if proc.poll() is None:proc.terminate()
            raise
        if serve:
            proc.stdin.write(b'begin\n')
            proc.stdin.flush()
            proc.stdin.close()
            proc.stdin=None
        def memory():
            out=Limits()
            ensure(fetchinfo(h,9,ct.byref(out),ct.sizeof(out),None))
            return dict(peak_committed_process=out.peak_process,peak_committed_job=out.peak_job,process_cap=out.process_cap)
        yield proc,memory
    finally:
        ensure(close(h))
        if proc is not None:
            proc.wait(timeout=30)
            for f in (proc.stdin,proc.stdout,proc.stderr):
                if f is not None and not f.closed:f.close()
def timed(args,folder,env,*,timeout=220,cap=8*1024**3):
    started=time.perf_counter_ns()
    with owned(args,folder,env,cap=cap) as (proc,memory):
        try:
            stdout,stderr=proc.communicate(timeout=timeout)
            details=dict(status='measured' if proc.returncode==0 else 'error',exit_code=proc.returncode)
        except subprocess.TimeoutExpired:
            stdout=stderr=b''
            details=dict(status='timeout',timeout_s=timeout,exit_code=None)
        details['wall_ns']=time.perf_counter_ns()-started
        details.update(memory())
        return stdout,stderr,details
if __name__=='__main__':
    assert sys.argv[1:]==['--selftest']
    env=os.environ.copy()
    folder=Path.cwd()
    args=[os.environ['PY10'],'-I','-B','-S','-X','utf8','-c','import sys; print(sys.version.split()[0])']
    out,err,ans=timed(args,folder,env)
    assert out.strip()==b'3.10.11' and ans['exit_code']==0 and ans['peak_committed_process']>0 and ans['process_cap']==8*1024**3
    print('Windows process and memory accounting OK',ans)
    with owned(args,folder,env,serve=True) as (p,mem):
        out,err=p.communicate(timeout=35)
        assert out.strip()==b'3.10.11' and not err and p.returncode==0 and mem()['process_cap']==0
    slow=args[:-1]+['import time;time.sleep(30)']
    out,err,ans=timed(slow,folder,env,timeout=.25)
    assert ans['status']=='timeout' and ans['wall_ns']<25_000_000_000
    print('Detached-child guard and bounded timeout OK')
