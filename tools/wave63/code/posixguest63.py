"""Test runner inside a separate guest containing only synthetic unit tests and two public binaries."""
import os,sys,platform,subprocess,hashlib,json
from pathlib import Path
def block(tag,args):
    if tag.startswith('socket.'):raise PermissionError(tag)
sys.addaudithook(block)
def sha(d):return hashlib.sha256(d).hexdigest()
def report(key,val):
    d=json.dumps(val,ensure_ascii=True,sort_keys=True,allow_nan=False,separators=(',',':'))
    print('OUT_'+key+' '+sha(d.encode())+' '+d,flush=True)
assert __debug__ and os.name=='posix' and sys.version_info[:3]==(3,11,18)
assert os.listdir('/sys/class/net')==['lo'] and str(Path.cwd())=='/experiment'
reg=json.loads(Path('registration.json').read_bytes())
info=json.loads(Path('manifest.json').read_bytes())
for n,h in info['contents'].items():assert sha(Path(n).read_bytes())==h
report('START',dict(python=sys.version.split()[0],kernel=platform.release(),distro=platform.libc_ver(),
   roles=info['roles'],source=sha(Path('manifest.json').read_bytes()),network_devices=0))
for role in info['roles']:
    args=[sys.executable,'-I','-B','-S','-X','utf8']
    if role=='links':args+=['testprocess.py']
    else:
        f='runtime/spanver-0.4.0.zip' if role=='runtime' else 'measured/Q-18651.zip'
        args+=['portable63.py',str(Path(f).resolve()),reg['archives'][f],'/tmp/'+role]
    print('NOW_'+role,flush=True)
    result=subprocess.run(args,capture_output=True)
    output=result.stdout.decode('utf8','replace')
    errors=result.stderr.decode('utf8','replace')
    audit=dict(rc=result.returncode,out=sha(result.stdout),err=sha(result.stderr))
    if role=='links':
        audit['started']='ENTRY_PYTEST' in output
        for z in output.splitlines():
            if z.startswith('TEST_RESULT '):audit['test']=json.loads(z[12:])
    elif result.returncode==0:audit['test']=json.loads(output)
    if result.returncode:
        print((output+'\n'+errors)[-2100:],flush=True)
    report(role,audit)
print('LAB_OK',flush=True)
