"""R64.2 worker. PYTHONPATH starts with original isolation and untouched synthetic inputs."""
import sys, os, json, hashlib, importlib.util
from pathlib import Path
ROOT=Path.cwd()
RUN=ROOT.parent
VENDOR=RUN.parent/'vendor'
ISO=ROOT/'tests/isolation'
LIB=Path(sys.executable).parent
assert sys.flags.utf8_mode and sys.flags.no_user_site and sys.dont_write_bytecode and not sys.flags.no_site
assert __debug__ and sys.version_info[:3]==(3,12,14)
assert ROOT==ROOT.resolve() and ROOT.name=='tree' and RUN.parent==Path('F:/Smarty_Chumkov_work/work/w66/regression')
assert Path(__file__).resolve()==RUN/'worker.py'
assert os.environ['PYTHONPATH'].split(os.pathsep)==list(map(str,[ISO,ROOT,VENDOR]))
assert not any('work\\repo' in p.lower() for p in sys.path)
assert all(Path(p).resolve().is_relative_to(d) for p in sys.path for d in [LIB if Path(p).resolve().is_relative_to(LIB) else RUN.parent])
assert 'spanver' not in sys.modules
assert Path(importlib.util.find_spec('spanver').origin)==ROOT/'spanver/__init__.py'
assert Path(sys.modules['sitecustomize'].__file__)==ISO/'sitecustomize.py'
guard=sys.modules['unit_data_guard']
assert guard._INSTALLED and guard.ROOT==ROOT and guard.BOOTSTRAP==ISO
assert Path(guard.__file__)==ISO/'unit_data_guard.py'
assert Path(os.environ['TMPDIR']).resolve()==RUN/'tmp'
expected=json.loads((RUN/'nodes.json').read_bytes())
assert len(expected)==len(set(expected))==70
opened=set()
signals=[]
subprocess_allowed=[]
def deny(event):
    signals.append(event)
    raise PermissionError('R64.1: unexpected operation '+event)
def audit(event,a):
    if event.startswith(('socket.','os.spawn','os.exec','webbrowser.')) or event in ('os.system','os.startfile','os.posix_spawn'):
        deny(event)
    if event=='subprocess.Popen':
        executable,argv,cwd,env=a
        if not isinstance(argv,(list,tuple)) or list(argv[:4])!=[sys.executable,'-m','spanver','verify'] or Path(cwd)!=ROOT or env is not None:
            deny(event)
        if len(subprocess_allowed)>=4:deny(event)
        subprocess_allowed.append('CLI verify')
    if event=='open' and not isinstance(a[0],int):
        name=os.fsdecode(a[0])
        if name.casefold()==os.devnull.casefold():return
        p=Path(name).resolve()
        writable=a[2] & (os.O_WRONLY|os.O_RDWR|os.O_APPEND|os.O_CREAT|os.O_TRUNC)
        if not p.is_relative_to(RUN) and (writable or not (p.is_relative_to(VENDOR) or p.is_relative_to(LIB))):
            deny('open outside scoped paths '+str(p))
        if p.is_relative_to(ROOT/'spanver'):
            if writable: deny('write to package')
            if p.suffix not in ('.pyc','.pyo'):
                opened.add(p.relative_to(ROOT).as_posix())
sys.addaudithook(audit)
import pytest
assert pytest.__version__=='9.2.0' and Path(pytest.__file__)==VENDOR/'pytest/__init__.py'
rows={}
collected=[]
collection_failures=[]
class Collect:
    def pytest_collection_finish(self,session):
        collected[:]=[item.nodeid for item in session.items]
        assert collected==expected
        assert session.config.rootpath==ROOT
        loaded={Path(m.__file__).resolve() for m in session.config.pluginmanager.get_plugins() if getattr(m,'__file__',None) and str(m.__file__).endswith('conftest.py')}
        assert loaded=={ROOT/'conftest.py',ROOT/'tests/conftest.py'}
        assert guard._INSTALLED and guard.ROOT==ROOT
        assert os.environ['PYTHONPATH'].split(os.pathsep)==list(map(str,[ISO,ROOT,VENDOR]))
    def pytest_collectreport(self,report):
        if report.failed:collection_failures.append(str(report.longrepr))
    def pytest_runtest_logreport(self,report):
        assert report.nodeid in expected
        obj=rows.setdefault(report.nodeid,{})
        assert report.when not in obj
        rec={'outcome':report.outcome}
        if report.failed or report.skipped:rec['message']=str(report.longrepr)
        obj[report.when]=rec
code=int(pytest.main(['-q','-c','pytest.ini','--log-file',str(RUN/'tmp/pytest.log'),'--color=no','--tb=short',*expected],plugins=[Collect()]))
origins={}
vendor=[]
for mod,m in list(sys.modules.items()):
    if mod=='spanver' or mod.startswith('spanver.'):
        p=Path(m.__file__).resolve()
        assert p.is_relative_to(ROOT/'spanver') and p.suffix=='.py'
        origins[mod]={'path':p.relative_to(ROOT).as_posix(),'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}
    if mod.split('.')[0] in ('pytest','_pytest','pluggy','colorama','iniconfig','packaging','pygments','py'):
        p=Path(m.__file__).resolve()
        assert p.is_relative_to(VENDOR)
        vendor.append(p.relative_to(VENDOR).as_posix())
payload=dict(python=sys.version,pytest=pytest.__version__,exitcode=code,guard_active=guard._INSTALLED,guard=str(guard.__file__),
             guard_root=str(guard.ROOT),configuration=['pytest.ini','conftest.py','tests/conftest.py'],
             pythonpath=os.environ['PYTHONPATH'],origins=origins,opened=sorted(opened),vendor=sorted(vendor),collected=collected,
             reports=rows,collection_errors=collection_failures,additional_audit_signals=signals,allowed_python_children=len(subprocess_allowed))
with (RUN/'pytest.json').open('xb') as f:f.write((json.dumps(payload,sort_keys=True,ensure_ascii=False)+'\n').encode('utf-8'))
raise SystemExit(code)
