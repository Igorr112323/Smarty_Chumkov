"""Author-created transfer exercises. Function-level, not a product qualification."""
from pathlib import Path
import sys,os,json,hashlib
R=Path(__file__).resolve().parent
D=R/'relation'
V=D/'transfer'
PLAN='1ac6264fa6acc3f86da294c8086ff7a2171bcbb20a437aca3a936e7ee3dacd67'
REL='8b4727f1a46f564051452d3cb86dc49bac6a27a479cd65fb9a3c0109c2daf116'
CASES='75bcdc726bd23a48965b8fed034d33f8cd4ad8eefececabc9a90a5cef842e217'
def pin(p,h):
    assert hashlib.sha256(p.read_bytes()).hexdigest()==h and p.resolve()==p
pin(V/'plan.md',PLAN);pin(V/'novel66.py',CASES);pin(D/'relation66b.py',REL)
pin(D/'probe66.py','9f412bf335d69ddcfc3c146921f4297a99da3f74828626b0445bd1f0155aeef0')
sys.path.insert(0,str(R))
from relation import probe66 as tech,relation66b as test
from relation.transfer.novel66 import battery
def sample():
    items,defer=battery()
    answered=[];checks=[];prepared=[]
    for i,(d,t,family)in enumerate(items):
        a,want=tech.from_marks(t);p=test.resolve(a,d)
        assert test.resolve(a,d)==p
        q=dict(model_output=a,document_text=d,pair_id='generated-'+str(i),spans=want)
        prepared.append(q)
        ready=p is not None
        if ready:answered.append((q,p))
        exact=ready and [{k:z[k]for k in ('start','end','type')}for z in p]==want
        checks.append([family,ready,exact])
    assert len(items)==125 and len(defer)==25
    nocall=sum(test.resolve(a,d)is None for d,a in defer)
    return prepared,answered,checks,nocall
def main(run):
    assert sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode and tech.re.fullmatch('[a-z]+[0-9]+',run)
    prepared,answered,checks,nocall=sample()
    doc=dict(plan=PLAN,code=tech.sha(Path(__file__)),version=sys.version.split()[0],
       frozen=REL,battery=CASES,n=len(prepared),resolved=len(answered),exact=sum(x[2]for x in checks),
       deferred=nocall,expected_defer=25,proof=hashlib.sha256(tech.enc((prepared,answered,checks,nocall))).hexdigest())
    (V/run).mkdir(exist_ok=True)
    p=V/run/(doc['version']+'.json')
    with p.open('xb')as h:h.write(tech.enc(doc)+b'\n');h.flush();os.fsync(h.fileno())
    print(doc['version'],doc['resolved'],doc['exact'],doc['deferred'],doc['proof'],tech.sha(p))
if __name__=='__main__':main(*sys.argv[1:])
