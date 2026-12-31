"""Separate process with stock sitecustomize and synthetic pytest ID list."""
import sys,os,json,hashlib,subprocess,importlib.util
from pathlib import Path
def no_network(event,items):
    if event.startswith(('socket.','webbrowser.')) or event in ('os.system','os.startfile','os.exec','os.spawn'):
        raise PermissionError('offline only')
sys.addaudithook(no_network)
root=Path('/experiment/repo')
assert __debug__ and Path.cwd()==root and sys.dont_write_bytecode
assert sys.flags.no_user_site and not sys.flags.no_site
original=root/'tests/isolation'
guard=sys.modules['unit_data_guard']
assert guard._INSTALLED and guard.ROOT==root and Path(guard.__file__)==original/'unit_data_guard.py'
assert Path(sys.modules['sitecustomize'].__file__)==original/'sitecustomize.py'
assert 'spanver' not in sys.modules
assert Path(importlib.util.find_spec('spanver').origin)==root/'spanver/__init__.py'
info=json.loads(Path('/experiment/manifest.json').read_bytes())
code="""import sys,os
from pathlib import Path
g=sys.modules['unit_data_guard']
assert g._INSTALLED and Path(g.__file__)==Path.cwd()/'tests/isolation/unit_data_guard.py'
for s in ['Dataset/x','artifacts/f','out/z.jsonl','tmp/y.csv']:assert g.forbidden_path(Path.cwd()/s)
print('POSIX-GUARD')
"""
child=subprocess.run([sys.executable,'-c',code],capture_output=True,check=True)
assert child.stdout.strip()==b'POSIX-GUARD'
import pytest
assert pytest.__version__==info['pytest']
class TestLog:
    def __init__(self):
        self.collected=[];self.results={};self.origins={};self.conftests=[]
    def pytest_collection_finish(self,session):
        self.collected.extend(n.nodeid for n in session.items)
        self.conftests=sorted(str(Path(q.__file__).relative_to(root)) for q in session.config.pluginmanager.get_plugins()
            if str(getattr(q,'__file__','')).endswith('/conftest.py') and Path(q.__file__).is_relative_to(root))
    def pytest_runtest_logreport(self,report):
        self.results.setdefault(report.nodeid,[]).append([report.when,report.outcome,hasattr(report,'wasxfail')])
tracker=TestLog()
rc=pytest.main(['-q','--tb=short','-p','no:cacheprovider','--basetemp=/tmp/tests','--log-file=/tmp/pytest.log',
               *info['nodes']],plugins=[tracker])
assert sys.modules['unit_data_guard']._INSTALLED
for name,module in sorted(list(sys.modules.items())):
    if name=='spanver' or name.startswith('spanver.'):
        origin=Path(module.__file__).resolve()
        assert origin.is_relative_to(root/'spanver') and origin.suffix=='.py'
        tracker.origins[name]=hashlib.sha256(origin.read_bytes()).hexdigest()
for filename,h in info['entries'].items():
    assert hashlib.sha256((Path('/experiment')/filename).read_bytes()).hexdigest()==h
ok=[['setup','passed',False],['call','passed',False],['teardown','passed',False]]
print('CASE64 '+json.dumps(dict(pytest=pytest.__version__,exit=int(rc),guard=True,child_guard=True,contents_unchanged=True,
     collected=tracker.collected,conftests=tracker.conftests,events=tracker.results,origins=tracker.origins,
     passes=sum(t==ok for t in tracker.results.values())),sort_keys=True,separators=(',',':')),flush=True)
raise SystemExit(rc)
