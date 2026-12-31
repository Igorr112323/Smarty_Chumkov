"""Re-use the exact 49-case analytical reference on the new reviewed archive."""
from pathlib import Path
import sys,os,hashlib,re,types
HERE=Path(__file__).resolve().parent
assert HERE==Path('F:/Smarty_Chumkov_work/work/w66/qa') and Path.cwd()==HERE
assert __debug__ and sys.flags.no_site and sys.flags.isolated and sys.flags.utf8_mode and sys.dont_write_bytecode
assert not (HERE/'__pycache__').exists()and all(Path(os.environ[x])==HERE for x in ('TEMP','TMP','TMPDIR'))
Q='aa49f90a746894101861532f622afc8b5bdf160bd4b70a8edf6a77400dea9343'
assert hashlib.sha256((HERE/'approval452.py').read_bytes()).hexdigest()==Q
sys.path.insert(0,str(HERE))
import approval452 as qa
BASE=qa.W65/'featureaudit'
PINS={'audit_features65':'de669da1aa917e732e0525fff7883ec186a47fefef47fb9bae4a6c1fbbf7cc40',
      'reference65':'3a2a608a0642ea18caf6d53d3bc136606fefd4a37300b1ada9560769d12051cc'}
def imported(name):
    module=types.ModuleType(name);p=BASE/(name+'.py')
    module.__file__=str(p)
    exec(compile(qa.get(p,PINS[name]),str(p),'exec'),module.__dict__)
    return module
def environment():
    qa.input_checks()
    qa.get(HERE/'approval452.py',Q)
    qa.get(qa.R/'broad/plan.md','050c1ee8dcb03a2333b86e9ae6df9a45ff2dd001305431615b65d95ca89f10c1')
    abi=sys.version.split()[0]
    exe={'3.10.11':qa.CP310,'3.12.14':qa.CP312}[abi]
    assert Path(sys.executable)==exe
    assert all(qa.get(BASE/(name+'.py'),h)for name,h in PINS.items())
    reg=qa.obj(BASE/'registration.json','443bd82b7458e1aa84c0932791c70b6f88ef22e9ba5fedcfeeb5f64154b735fb')
    assert reg['python'][abi]==qa.MARKS[exe]==qa.h(exe.read_bytes())
    return dict(python=abi,engine=qa.MARKS[exe],dependencies=PINS,approval=Q,code=qa.h(qa.get(Path(__file__))))
def go(sig,tag):
    env=environment()
    r=imported('reference65')
    a=imported('audit_features65')
    assert len(r.examples())==49 and r.EPS==1e-12
    if sig=='static':
        assert tag=='static'
        code=qa.get(qa.R/'origin/spanver/product.py','690ffa7893cf2ed8d10c4201313812ccf8f1c8de66a9b96cf5b3a12b388f75bd')
        print('No product called',env['python'],len(r.examples()),a.inspect_verify(code)['compact_calls_in_source_order'])
        return
    assert re.fullmatch('f[0-9]+',tag)
    out=HERE/'features'/tag/(env['python']+'.json')
    assert not out.exists()
    source=qa.approved('a2',sig)
    mark,folder,rec,index,exe,proof=source
    files=qa.scrutinize(qa.get(folder/qa.ARCH,mark['zip']),index)
    assert all(a.member_ok(k)for k in files)and a.CORE<=set(files)
    assert files[a.LINKS['code']]==qa.get(qa.R/'origin/spanver/product.py','690ffa7893cf2ed8d10c4201313812ccf8f1c8de66a9b96cf5b3a12b388f75bd')
    evidence=a.inspect_verify(files[a.LINKS['code']])
    result=a.exercise_verified(folder/'expanded',files,mark['method'],r,evidence)
    assert source==qa.approved('a2',sig) and env==environment()
    report=dict(utc=qa.utc(),zip=mark['zip'],receipt=mark['receipt'],method=mark['method'],version=env['python'],
            registered=sig,environment=env,source=evidence,comparison=result)
    token=qa.issue(out,report)
    print('Feature reference',env['python'],result['synthetic_pairs'],result['totals']['token_count'],result['scalar_comparisons'],
           max(result['max_abs_by_port'].values()),token)
if __name__=='__main__':go(*sys.argv[1:])
