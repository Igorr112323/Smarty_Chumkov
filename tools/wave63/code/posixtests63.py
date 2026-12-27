"""In-guest POSIX-only supplement. Read the same two tests, with their original conftest."""
import sys,os,json,pathlib,hashlib
from pathlib import Path
from xml.etree import ElementTree as ET
def block(tag,args):
    if tag.startswith('socket.'):raise PermissionError(tag)
sys.addaudithook(block)
assert __debug__ and sys.flags.isolated and sys.dont_write_bytecode and sys.flags.no_site
assert os.name=='posix' and os.listdir('/sys/class/net')==['lo']
root=Path('/experiment/repo')
os.chdir(root)
sys.path[:0]=[str(root/'tests/isolation'),str(root),'/experiment/packages']
os.environ['PYTEST_DISABLE_PLUGIN_AUTOLOAD']='1'
os.environ['PYTHONPATH']=str(root/'tests/isolation')+':'+str(root)
p=Path('/tmp/real-folder');p.mkdir()
file=p/'real-file'
file.write_text('self-test')
alias=Path('/tmp/alias')
alias.symlink_to(p,target_is_directory=True)
link=Path('/tmp/file-link');link.symlink_to(file,target_is_directory=False)
assert alias.is_dir() and alias.is_symlink() and link.is_file() and link.is_symlink()
assert (alias/'real-file').read_text()==link.read_text()=='self-test'
reg=json.loads(Path('/experiment/registration.json').read_bytes())
import pytest,unit_data_guard
assert pytest.__version__==reg['pytest'] and unit_data_guard.ROOT.resolve()==root
unit_data_guard.install()
for name in ('Dataset/x','artifacts/y','out/check.jsonl'):
    assert unit_data_guard.forbidden_path(root/name)
print('ENTRY_PYTEST',flush=True)
rc=pytest.main(['-q','-ra','--tb=short','-p','no:cacheprovider','--basetemp','/tmp/suite',
                 '--junitxml','/tmp/tests.xml',*reg['tests']])
suite=ET.parse('/tmp/tests.xml').getroot().find('testsuite')
detail={q:int(suite.get(q)) for q in ('tests','errors','failures','skipped')}
detail['passed']=detail['tests']-sum(detail[q] for q in ['errors','failures','skipped'])
cases=[dict(module=x.get('classname'),name=x.get('name'),status='passed' if not len(x) else x[0].tag)
       for x in suite.findall('testcase')]
print('TEST_RESULT '+json.dumps(dict(exit=int(rc),summary=detail,pytest=pytest.__version__,cases=cases,
       guard=unit_data_guard._INSTALLED,native_before=True,xml=hashlib.sha256(Path('/tmp/tests.xml').read_bytes()).hexdigest()),
       sort_keys=True,separators=(',',':')),flush=True)
raise SystemExit(rc)
