"""Standard PEP 552 checked hash compilation of our own static Python sources only."""
import os,sys,json,py_compile,io,subprocess,base64,tempfile
from pathlib import Path

def worker():
    assert sys.version_info[:3]==(3,10,11)
    assert os.environ.get('PYTHONHASHSEED')=='0'
    assert os.environ.get('PYTHONNOUSERSITE')=='1'
    src=json.loads(sys.stdin.buffer.read())
    out={}
    with tempfile.TemporaryDirectory(dir=Path(os.environ['TMP'])) as scratch:
        for name,data in src.items():
            assert name.startswith('spanver/') and len(name.split('/'))==2 and name.endswith('.py')
            source=Path(scratch)/name
            source.parent.mkdir(exist_ok=True)
            source.write_bytes(base64.b64decode(data,validate=True))
            pyc=Path(py_compile.compile(str(source),dfile=name,doraise=True,optimize=0,
                      invalidation_mode=py_compile.PycInvalidationMode.CHECKED_HASH))
            buf=pyc.read_bytes()
            assert buf[4:8]==b'\3\0\0\0'
            out[pyc.relative_to(scratch).as_posix()]=base64.b64encode(buf).decode('ascii')
    sys.stdout.buffer.write(json.dumps(out).encode())

def genpyc(contents):
    e={k:v for k,v in os.environ.items() if k.upper() not in ('PYTHONHOME','PYTHONPATH','PYTHONPYCACHEPREFIX')}
    e.update(PYTHONNOUSERSITE='1',PYTHONHASHSEED='0',PYTHONDONTWRITEBYTECODE='1')
    stdin=json.dumps({n:base64.b64encode(d).decode('ascii') for n,d in contents.items()}).encode('ascii')
    proc=subprocess.run([os.environ['PY10'],'-B','-S','-X','utf8',str(Path(__file__).resolve())],cwd=Path(__file__).parent,
                         input=stdin,capture_output=True,timeout=60,env=e)
    if proc.returncode:raise ValueError(proc.stderr.decode('utf8',errors='replace')[-600:])
    return {n:base64.b64decode(v) for n,v in json.loads(proc.stdout).items()}

def candidate(code):
    wanted=('product.py','share_calibration.py','answer_risk.py','russian_stem.py')
    sources={n:d for n,d in code.items() if n.endswith('63.py') or n.split('/')[-1] in wanted}
    return genpyc(sources)
if __name__=='__main__':worker()
