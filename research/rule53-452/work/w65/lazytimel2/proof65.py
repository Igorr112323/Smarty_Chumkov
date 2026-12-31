"""Explicit engineering package; original timer/validator. No official inputs beyond synthetic benchmarks."""
import hashlib,json,sys,os,csv
from pathlib import Path
U=Path(__file__).resolve().parent.parent
D=U/'lazytimel2'
T=U/'timing'
NAME='spanver-0.2.3+rule53.zip'
SREG='6343f346880727734befacbadec550f5f5e817b97e1a3326f55c844e25efc154'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p):return json.loads(p.read_bytes())
def confirm(folder,sig):
    assert folder.parent==U and folder.name.startswith('lazy')
    assert __debug__ and U==Path('F:/Smarty_Chumkov_work/work/w65')
    assert sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode
    assert sys.version.split()[0]=='3.12.14' and Path(os.environ['TEMP']).drive=='F:'
    assert sha(folder/'registration.json')==sig
    reg=read(folder/'registration.json')
    assert sha(folder/'plan.md')==reg['plan']
    for p,h in reg['inputs'].items():assert sha(U/p)==h,p
    sys.path.insert(0,str(T))
    import time65b as tm
    assert Path(tm.__file__).resolve()==T/'time65b.py'
    g=tm.g
    assert sha(Path(tm.__file__))=='f98445ee2fcea7c5529abf3f65bab19d8fcc5c63db37f82dae67c81dd23257e2'
    return tm,g,reg
def mirror(g,src,copy,receipt):
    assert sha(src/NAME)==receipt['zip'] and receipt==read(src/'receipt.json')
    assert sha(src/'members.json')==receipt['members'] and sha(src/'approval.json')==receipt['approved']
    members=read(src/'members.json')
    g.compare_tree(src/'expanded',members)
    assert copy.resolve()==copy and U/'package' in copy.parents
    copy.mkdir(parents=True)
    for n in ['approval.json','members.json','receipt.json',NAME]+['expanded/'+k for k in members]:
        old=src/n
        p=copy/n
        assert p.resolve()==p and old.resolve()==old and src in old.parents and copy in p.parents
        p.parent.mkdir(parents=True,exist_ok=True)
        with p.open('xb')as out:out.write(old.read_bytes())
        assert sha(p)==sha(old)
    g.compact_tree(copy,receipt['zip'],sha(src/'receipt.json'))
def measure(tm,g,reg,folder,source,copy,approval):
    receipt=read(source/'complete.json')['receipt']
    assert approval==sha(source/'complete.json')
    args=tm.cli(['preview','--tag',reg['test'],'--arms','compact','--abis','both'])
    args.package=copy.relative_to(U).as_posix()
    args.zip_sha256=receipt['zip']
    args.receipt_sha256=sha(source/'copy-1/receipt.json')
    run=tm.fresh(T/'runs',args.tag)
    try:
        g.put(run/'launch.json',dict(options=vars(args),utc=g.utc(),script=sha(Path(__file__)),technical=approval,
                  previous=sha(Path(tm.__file__)),bindings=sha(Path(g.__file__)),registration=sha(folder/'registration.json')))
        temp=run/'tmp';temp.mkdir()
        for key in ('TEMP','TMP','TMPDIR'):os.environ[key]=str(temp)
        bench,identities=g.load_bench()
        material,fixtures,recheck=tm.release_inputs(run,args)
        res=tm.campaign(run,args,bench,identities,material,fixtures,tm.route,recheck)
        assert res['integrity_ok'] and res['engineering'] and res['valid_measurements']==10
        prior={}
        for base in (T/'runs/i2first',T/'runs/l1first',run):
            with (base/'results.csv').open(encoding='utf-8-sig',newline='')as f:
                rows=list(csv.DictReader(f))
            found={}
            for r in rows:
                if r['series'].startswith('compact-'):
                    name=(r['series'],r['scenario'])
                    assert name not in found
                    found[name]=[r[x] for x in ('answer_sha256','document_sha256','limit','internal','method','tokens','spans','token_features')]
            assert len(found)==10
            if prior:assert found==prior
            prior=found
        g.put(folder/'comparison.json',dict(utc=g.utc(),session=sha(run/'complete.json'),csv=sha(run/'results.csv'),
              previous=sha(T/'runs/i2first/results.csv'),registration=sha(folder/'registration.json'),parsed_equal=10))
        print('Complete',sha(run/'complete.json'),sha(folder/'comparison.json'),flush=True)
    except BaseException:
        import traceback
        g.put(run/'failure.json',dict(utc=g.utc(),error=traceback.format_exc()))
        raise
def main():
    tm,g,reg=confirm(D,SREG)
    assert reg['technical']=='l2' and reg['test']=='l2first'
    src=U/'lazy2/l2'
    copy=U/'package/lazy2/l2/copy-1'
    assert sha(src/'complete.json')=='bd05a0f1a87756515642f38de53b8e780f926f6b28023680c58f1e0d2d7ada08'
    if sys.argv[1:]==['mirror']:
        mirror(g,src/'copy-1',copy,read(src/'complete.json')['receipt'])
        print('Confirmed',sha(copy/NAME),sha(copy/'receipt.json'))
    elif sys.argv[1:]==['measure']:measure(tm,g,reg,D,src,copy,sha(src/'complete.json'))
    else:raise ValueError('mirror or measure')
if __name__=='__main__':main()
