"""Process-local one-CPU and 3 GiB working limits. Only this task and its children."""
import os,sys,ctypes as ct
from pathlib import Path
from ctypes import wintypes as wt
ROOT=Path(__file__).resolve().parent
LIMIT=3*1024**3
HANDLE=wt.HANDLE
UINT=wt.DWORD
SIZE=ct.c_size_t
LL=ct.c_longlong
P=ct.c_void_p
class Basic(ct.Structure):
    _fields_=[('process_time',LL),('job_time',LL),('flags',UINT),('min_set',SIZE),('max_set',SIZE),
             ('max_processes',UINT),('affinity',SIZE),('priority',UINT),('schedule',UINT)]
class Limits(ct.Structure):
    _fields_=[('basic',Basic),('io',ct.c_ulonglong*6),('process_cap',SIZE),('job_cap',SIZE),
              ('peak_process',SIZE),('peak_job',SIZE)]
def ensure(ok):
    if not ok:raise ct.WinError(ct.get_last_error())
def task_limits():
    assert os.name=='nt' and ct.sizeof(Limits)==144
    kernel=ct.WinDLL('kernel32',use_last_error=True)
    def api(name,rt,*args):
        f=getattr(kernel,name)
        f.restype=rt
        f.argtypes=args
        return f
    h=api('CreateJobObjectW',HANDLE,P,wt.LPCWSTR)(None,None)
    ensure(h)
    proc=api('GetCurrentProcess',HANDLE)()
    available=SIZE()
    system=SIZE()
    ensure(api('GetProcessAffinityMask',wt.BOOL,HANDLE,P,P)(proc,ct.byref(available),ct.byref(system)))
    mask=available.value
    if not mask:raise RuntimeError('No logical processor assigned')
    limits=Limits()
    limits.basic.flags=0x200|0x10 # JOB_MEMORY and AFFINITY
    limits.job_cap=LIMIT
    if not mask & 128:raise RuntimeError('Processor 7 unavailable')
    limits.basic.affinity=128
    ensure(api('SetInformationJobObject',wt.BOOL,HANDLE,UINT,P,UINT)(h,9,ct.byref(limits),ct.sizeof(limits)))
    ensure(api('AssignProcessToJobObject',wt.BOOL,HANDLE,HANDLE)(h,proc))
    info=api('QueryInformationJobObject',wt.BOOL,HANDLE,UINT,P,UINT,P)
    def stats():
        data=Limits()
        ensure(info(h,9,ct.byref(data),ct.sizeof(data),None))
        assert data.job_cap==LIMIT and data.basic.affinity.bit_count()==1
        return {'cpu_mask':data.basic.affinity,'job_limit':data.job_cap,'peak_job_bytes':data.peak_job}
    return stats
def local_env(path=None):
    path=ROOT/'scratch' if path is None else Path(path)
    assert ROOT in path.resolve().parents
    path.mkdir(exist_ok=True,parents=True)
    keep={'WINDIR','SYSTEMROOT','COMSPEC','NUMBER_OF_PROCESSORS','PROCESSOR_ARCHITECTURE',
          'PROCESSOR_IDENTIFIER','PROGRAMFILES','PROGRAMFILES(X86)','SYSTEMDRIVE','PATHEXT','PATH'}
    env={k:v for k,v in os.environ.items() if k.upper() in keep}
    env.update(TEMP=str(path),TMP=str(path),TMPDIR=str(path),PYTHONNOUSERSITE='1',PYTHONHASHSEED='0',
               PYTHONDONTWRITEBYTECODE='1',PYTHONUTF8='1',PYTHONIOENCODING='utf8',USERPROFILE=str(path),
               HOME=str(path),APPDATA=str(path/'app'),LOCALAPPDATA=str(path/'local'),XDG_CACHE_HOME=str(path/'cache'),
               PYINSTALLER_CONFIG_DIR=str(path/'pyinstaller'),HF_HUB_OFFLINE='1',TRANSFORMERS_OFFLINE='1',
               OPENBLAS_NUM_THREADS='1',MKL_NUM_THREADS='1',OMP_NUM_THREADS='1',NUMEXPR_NUM_THREADS='1')
    return env
if __name__=='__main__':
    reader=task_limits()
    print(reader())
