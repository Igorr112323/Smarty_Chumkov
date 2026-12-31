"""Rebuild into an empty local directory with the exact approved XK sources."""
import os,sys,subprocess,hashlib,json,re
from pathlib import Path
D=Path(__file__).resolve().parent
assert __debug__ and D==Path(os.environ['WORK64'])/'xk' and D==Path('F:/Smarty_Chumkov_work/work/w64/xk')
assert len(sys.argv)==2 and re.fullmatch(r'[a-zA-Z0-9_-]{1,48}',sys.argv[1])
out=D/'replay'/sys.argv[1]
assert out.resolve()==out and not out.exists()
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p):return json.loads(p.read_bytes())
manifest={line.split('  ',1)[1]:line.split('  ',1)[0] for line in (D/'SHA256SUMS.txt').read_text(encoding='utf8').splitlines() if line}
out.mkdir(parents=True)
(out/'support').mkdir()
for name in ('plan.md','registration.json','fit_xk.py','xk64.py','xk_loss.py','check_xk.py','audit_xk.py','audit_support.py','support/plan.md','support/registration.json'):
    assert sha(D/name)==manifest[name]
    with (out/name).open('xb') as f:f.write((D/name).read_bytes())
    assert sha(out/name)==sha(D/name)
for command in ('fit_xk.py','audit_xk.py','audit_support.py'):
    subprocess.run([sys.executable,'-B','-u',str(out/command)],check=True,cwd=D.parent)
files=['menu.json','counts.csv','local/C_gkf.i4','local/C_v7.i4','local/coords.json','local/fold-indices.json',
       'standalone-3.10.11.json','standalone-3.12.14.json']
files.extend(p.relative_to(D).as_posix() for p in sorted((D/'models').glob('*.json')))
files.extend(p.relative_to(D).as_posix() for p in sorted((D/'audit').glob('*.csv')))
for key in files:
    assert sha(out/key)==sha(D/key)==manifest[key],key
for key in ('chosen','frozen','nested','diagnostics','eligible','C','definitions'):
    assert read(out/'lock.json')[key]==read(D/'lock.json')[key]
assert read(out/'results.json')['metrics']==read(D/'results.json')['metrics']
for key in ('checked','hits','folds'):
    assert read(out/'support/receipt.json')[key]==read(D/'support/receipt.json')[key]
proof=dict(files={key:sha(out/key) for key in files},matches=True,number=len(files))
with (out/'replay.json').open('x',encoding='utf8') as f:json.dump(proof,f,sort_keys=True)
print('XK exact replay',len(files),sha(out/'replay.json'))
