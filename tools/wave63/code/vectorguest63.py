"""Guest-side isolated child. All inputs are generated text or public executable files."""
from pathlib import Path
import os,sys,subprocess,hashlib,json
def sha(b):return hashlib.sha256(b).hexdigest()
def reject(e,a):
    if e.startswith('socket.'):raise PermissionError(e)
sys.addaudithook(reject)
assert __debug__ and sys.version_info[:3]==(3,11,18) and os.listdir('/sys/class/net')==['lo']
m=json.loads(Path('manifest.json').read_bytes())
for f,h in m['files'].items():assert sha(Path(f).read_bytes())==h
args=[sys.executable,'-I','-B','-S','-X','utf8','vectortrial63.py','compare','runtime.zip','/tmp/work','reference.json']
p=subprocess.run(args,capture_output=True)
if p.returncode:
    print(p.stderr.decode('utf8','replace')[-1300:],flush=True)
    raise SystemExit(p.returncode)
result=json.loads(p.stdout)
assert result['reference']==m['files']['reference.json'] and result['driver']==m['files']['vectortrial63.py']
print('MATH '+sha(p.stdout.strip())+' '+p.stdout.strip().decode('ascii'),flush=True)
print('LAB_OK',flush=True)
