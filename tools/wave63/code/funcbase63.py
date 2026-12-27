"""Local release identity. No invocation of any protected evaluator or dataset."""
from common63 import *
from freeze63 import read_final,LOCKED,RANK
from mixdiag63 import PIN
from delivery63 import BASE
from compat63 import unpacked,archive
from pathlib import Path
import subprocess,zipfile,io,tempfile
BASELINE=Path(os.environ['BASE62'])
FUNCTION=RUN/'function'
RELEASE=FUNCTION/'runtime.json'
WORKER=CODE/'funcworker63.py'
FORMER='3fd853931158bc83710c85508dcbf4de94d0e42f99730d8b28490091f98869e5'
def env_clean():
    options={'TEMP','TMP','TMPDIR','WINDIR','SYSTEMROOT','COMSPEC','NUMBER_OF_PROCESSORS','PROCESSOR_ARCHITECTURE',
             'PROCESSOR_IDENTIFIER','PROGRAMFILES','PROGRAMFILES(X86)','SYSTEMDRIVE','PATHEXT'}
    env={k:v for k,v in os.environ.items() if k.upper() in options}
    env['PATH']=str(Path(os.environ['PY10']).parent)+os.pathsep+os.path.join(os.environ['SystemRoot'],'System32')
    return env
def run_process(folder,tag,kind,rows,timeout=1800,exe=None):
    assert len(rows)>0 and all(len(r)==2 and all(type(x) is str for x in r) for r in rows)
    command=[exe or os.environ['PY10'],'-I','-B','-S','-X','utf8',str(WORKER),kind,tag]
    p=subprocess.run(command,input=jbytes(rows),capture_output=True,env=env_clean(),cwd=folder,timeout=timeout)
    if p.returncode:
        err=p.stderr.decode('utf8','replace').splitlines()
        result=err[-1].split(':')[0] if err else str(p.returncode)
        raise RuntimeError((tag,kind,result))
    out=json.loads(p.stdout)
    assert out['method']==tag and out['count']==len(rows)==len(out['records'])
    if exe is None:assert out['python']=='3.10.11'
    return out
def verify_directory(p,folder,expected):
    raw=p.read_bytes()
    assert hashlib.sha256(raw).hexdigest()==expected
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        files=set(z.namelist())
        assert len(files)==len(z.namelist()) and not z.testzip()
        actual={f.relative_to(folder).as_posix() for f in folder.rglob('*') if f.is_file()}
        assert actual==files
        assert all(z.read(fn)==(folder/fn).read_bytes() for fn in files)
    return len(files)
def previous(series):
    p=BASELINE/('baseline/spanver-0.2.3.zip' if series=='023' else 'spanver-0.3.0.zip')
    assert series in ('023','030')
    check=BASE if series=='023' else FORMER
    assert sha(p)==check
    to=FUNCTION/('old'+series)
    if not to.exists():
        to.mkdir(parents=True)
        with zipfile.ZipFile(p) as z:
            for fn in z.namelist():
                assert to in (to/fn).resolve().parents and '\\' not in fn
                if (to/fn).exists():raise FileExistsError(fn)
                z.extract(fn,to)
    n=verify_directory(p,to,check)
    return p,to
def selected():
    a=read_final()
    it=a['item']
    p=archive(it)
    u=unpacked(it)
    assert verify_directory(p,u,it['sha256'])==it['files']
    return it,p,u
def runtime():
    assert plan('functional')==PIN
    a=read_final()
    it=a['item']
    info=read(RELEASE)
    p=RUN/info['archive'];u=RUN/info['directory']
    assert RUN in p.resolve().parents and RUN in u.resolve().parents
    assert info['frozen']==sha(LOCKED) and info['original']==it['sha256']
    assert info['name']==it['name'] and info['plan']==PIN
    n=verify_directory(p,u,info['sha256'])
    assert n==info['files'] and p.stat().st_size==info['bytes']
    assert sha(u/'spanver/compact63.dat')==it['model_sha256']==info['model']
    assert sha(u/'spanver/web.py')==it['web']==info['web']
    assert sha(u/'spanver/share_calibration.json')==it['share_calibration']==info['calibration']
    assert info['version']==it['version']=='0.4.0'
    assert sha(WORKER)==info['worker']
    return info,p,u
def start_proof(run_label):
    info,p,u=runtime()
    note=dict(utc=now(),plan=PIN,frozen=sha(LOCKED),runtime=sha(RELEASE),release=info['sha256'],method=info['name'],
          worker=sha(WORKER),script=sha(CODE/(run_label+'.py')),shared=sha(Path(__file__)),protocol='1.0.0')
    return note,info,p,u
def run_rows(data):return [(r['model_output'],r['document_text']) for r in data]
def registered(path,proof):
    if path.exists():
        a=read(path)
        assert all(k=='utc' or a[k]==v for k,v in proof.items())
        return a
    return lock(path,proof)
