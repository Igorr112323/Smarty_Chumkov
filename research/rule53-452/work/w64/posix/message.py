"""In-guest POSIX test inspection, no user input. Starts before any imports from the package."""
import os,sys,json,hashlib,subprocess,platform
from pathlib import Path
def no_socket(event,args):
    if event.startswith('socket.'):raise PermissionError('network disabled')
sys.addaudithook(no_socket)
def hashbytes(data):return hashlib.sha256(data).hexdigest()
def output(key,data):
    blob=json.dumps(data,sort_keys=True,ensure_ascii=True,allow_nan=False,separators=(',',':'))
    print('POS64 '+key+' '+hashbytes(blob.encode())+' '+blob,flush=True)
assert __debug__ and os.name=='posix' and sys.version_info[:3]==(3,11,18)
assert set(os.listdir('/sys/class/net'))=={'lo'} and str(Path.cwd())=='/experiment'
manifest=Path('manifest.json')
info=json.loads(manifest.read_bytes())
for n,h in info['entries'].items():assert hashbytes(Path(n).read_bytes())==h
output('START',dict(python=sys.version.split()[0],kernel=platform.release(),libc=platform.libc_ver(),
      archive=info['archive'],source=hashbytes(manifest.read_bytes()),network_devices=0,contents=len(info['entries'])))
base=Path('/experiment/repo')
env=dict(os.environ, PYTHONPATH=':'.join([str(base/'tests/isolation'),str(base),'/experiment/tools']),
         PYTEST_DISABLE_PLUGIN_AUTOLOAD='1',PYTHONDONTWRITEBYTECODE='1',PYTHONNOUSERSITE='1',PYTHONUTF8='1')
test=subprocess.run([sys.executable,'-s','-B','-u','/experiment/check.py'],cwd=base,capture_output=True,env=env)
stdout=test.stdout.decode('utf8','replace')
err=test.stderr.decode('utf8','replace')
result=dict(rc=test.returncode,stdout=hashbytes(test.stdout),stderr=hashbytes(test.stderr),payload=None)
for line in stdout.splitlines():
    if line.startswith('CASE64 '):
        assert result['payload'] is None
        result['payload']=json.loads(line[7:])
if test.returncode:
    print('FAILURE DETAILS',stdout[-1400:],err[-1200:],flush=True)
output('RESULT',result)
print('LAB_OK',flush=True)
