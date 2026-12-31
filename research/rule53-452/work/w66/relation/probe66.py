"""Author-created probes, distinct from any approval set."""
from pathlib import Path
import hashlib,json,re,math,sys,importlib,os
D=Path(__file__).resolve().parent
R=D.parent
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def enc(o):return json.dumps(o,ensure_ascii=False,allow_nan=False,sort_keys=True,separators=(',',':')).encode()
def check(p,hash):
    assert p.resolve()==p and sha(p)==hash
    return p
def noshare(event,args):
    if event=='open'and isinstance(args[0],(str,bytes)):
        x=os.fsdecode(args[0]).replace(chr(92),'/').lower()
        if x.endswith(('.jsonl','.ndjson','.parquet','/splits.json'))or any(n in x for n in ('/qualification/','/m7/','semantic_acceptance','/validation/','/held','/extra/')):raise RuntimeError()
        if args[2]&(os.O_CREAT|os.O_WRONLY|os.O_RDWR|os.O_TRUNC)and not x.startswith('f:/'):raise RuntimeError()
    if event.startswith('socket.')or event in ('subprocess.Popen','os.remove','os.rename','os.rmdir'):raise RuntimeError()
sys.addaudithook(noshare)
assert R==Path('F:/Smarty_Chumkov_work/work/w66')and sys.dont_write_bytecode and __debug__
PLAN='c8bcf9507bbfc0c26c4ff5521c932e86164bb04453e281c680f05a3c51060637'
TEST='e0492e4c2de35475a0ad588c3217d89393e9ddf30b87b5dc357a323e05121b47'
BANK='bc335eb5de2f9f5838695af4ace898bd27bb8fbc09abd3fdc58184f50be49ad8'
check(D/'plan.md',PLAN);check(D/'examples66.py',TEST);check(R/'origin/spanver/facts65.py',BANK)
sys.path.insert(0,str(R))
from relation.examples66 import CASES,DEFER
def from_marks(t):
    result=[];last=0;a=''
    for m in re.finditer(r'\[([a-z_]+)\|([^\[\]]+)\]',t):
        a+=t[last:m.start()];l=len(a);a+=m[2]
        result.append(dict(start=l,end=len(a)-1,type=m[1]))
        last=m.end()
    a+=t[last:]
    assert '['not in a and ']'not in a
    return a,result
def exercise(ver,hash):
    assert re.fullmatch('[a-z]+',ver)
    name='relation66'+ver
    path=check(D/(name+'.py'),hash)
    program=importlib.import_module('relation.'+name)
    assert Path(program.__file__)==path
    pred=[];truth=[];fail=[];kind=[];hold=[]
    for i,(d,tagged)in enumerate(CASES):
        a,g=from_marks(tagged)
        truth.append(dict(pair_id='example'+str(i),model_output=a,document_text=d,spans=g))
        p=program.resolve(a,d);assert p==program.resolve(a,d)
        if p:
            assert all(0<=s['start']<=s['end']<len(a)and 0<=s['risk']<=1 and 0<=s['confidence']<=1 for s in p)
        pred.append(p)
        if p is None or [{k:r[k]for k in ('start','end','type')}for r in p]!=g:fail.append(i)
        if p is not None and len(g)==len(p)and any(u['type']!=v['type']for u,v in zip(p,g)):kind.append(i)
    for i,(d,a)in enumerate(DEFER):
        if program.resolve(a,d)is not None:hold.append(i)
    for a,d in [('нет',''),('','есть'),('а'*2501,'источник'),('текст','б'*24001),
                ('Книга пришла. '*65,'Книга вышла. '*65),('превышение '*160,'превышение '*800)]:
        assert program.resolve(a,d)is None
    return dict(version=sys.version.split()[0],name=name,module=hash,plan=PLAN,examples=TEST,runner=sha(Path(__file__)),
        bank=BANK,total=len(pred),support=len(pred)-len(fail),exact_miss=fail,expected_defer=len(DEFER),unexpected=hold,
        kind=kind,prediction_sha256=hashlib.sha256(enc(pred)).hexdigest(),bounds=6),pred,truth
def main(ver,hash,attempt):
    assert sys.flags.isolated and sys.flags.no_site and re.fullmatch('s[0-9]+',attempt)
    result,pred,truth=exercise(ver,hash)
    out=D/attempt;out.mkdir(exist_ok=True)
    f=out/(result['version']+'.json')
    with f.open('xb')as h:h.write(enc(result)+b'\n');h.flush();os.fsync(h.fileno())
    print(result['version'],sha(f),result['support'],result['total'],'atomic',result['exact_miss'],'nondefer',result['unexpected'])
if __name__=='__main__':main(*sys.argv[1:])
