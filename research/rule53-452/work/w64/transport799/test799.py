"""Both supported interpreters, synthetic input only."""
from pathlib import Path
import sys,os,hashlib,subprocess,json
D=Path(__file__).resolve().parent
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
assert sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode and __debug__
results={}
for interp,v in [(os.environ['PY10'],'3.10.11'),(sys.executable,'3.12.14')]:
    call=[interp,'-I','-B','-S','-X','utf8',str(D/'verify799.py')]
    z=subprocess.run(call,cwd=D,capture_output=True,timeout=300)
    if z.returncode:
        print(z.stderr.decode('utf8')[-900:])
        raise ValueError('isolated worker failed')
    r=json.loads(z.stdout)
    assert r['python']==v
    results[v]=r
    print(v,len(r['results']),{k:sum(q[k] for q in r['results']) for k in ['inputs','blocks','above','below','positive','empty','transitions']},flush=True)
assert results['3.10.11']['results']==results['3.12.14']['results']
out=D/'artificial.json'
data=json.dumps(dict(check=sha(Path(__file__)),verified=results,synthetic=True),sort_keys=True,indent=2)+'\n'
if not out.exists():
    with out.open('x',encoding='utf-8',newline='\n') as a:a.write(data)
assert out.read_bytes()==data.encode()
print('SHA-256',sha(out))
