"""One registered synthetic shape only. Redirect printed vector only within a local comparison."""
from pathlib import Path
import hashlib,importlib.util,sys
top=Path.cwd()
def check(name,sha):
    if hashlib.sha256((top/name).read_bytes()).hexdigest()!=sha:raise ValueError(name)
check('check65d.py','a40cc8ba381fff10991980ee8ebf5212095e63d9ea01f112ec3b084f0288bc0d')
check('proof310.json','e3f509cf50231821c4d61908d386ddc553396e77ad642e1254314f4819fdff9a')
check('proof312.json','ccafc1c8fb13e5d7b7e5c3cc16d2ae1d58185fac2f45fec3cb6ce52942ec47fb')
spec=importlib.util.spec_from_file_location('checked',top/'check65d.py')
c=importlib.util.module_from_spec(spec)
spec.loader.exec_module(c)
proofs=[c.json.loads((top/('proof'+v+'.json')).read_bytes()) for v in ('310','312')]
a,b=proofs
for name in ('rows','calibration','delta','before','import_L1','import_L2','GP','inputs_sha','proof'):
    c.need(a[name]==b[name],'ABI '+name)
c.need(a['interfaces'].keys()==b['interfaces'].keys(),'helper names')
c.need([k for k,v in a['interfaces'].items() if b['interfaces'][k]!=v]==['shape'],'known inter-version difference')
proof=next(row for row in proofs if row['python']==sys.version.split()[0])
c.ROOT=c.W/c.l1/'expanded'
def own(src):
    m=c.Memory(src); m.attach()
    try:
        from spanver.evidence34 import shape
        output=shape(*c.PAIRS['near'])
        c.need(c.canonical(output)==proof['interfaces']['shape'],'own synthetic shape')
        return output
    finally:m.detach()
base=own(c.files)
changed=own(c.result)
c.need(c.js(base)==c.js(changed),'intra-ABI')
print(c.js(base).decode('utf8'))
