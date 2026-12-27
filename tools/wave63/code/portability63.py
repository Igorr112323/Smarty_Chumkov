"""Technical suite for Python packages. Uses synthetic inputs only."""
from ops63 import *
import compat63
def do(info,z,base):
    assert info['sha256']==sha(z)
    runner=CODE/'portable63.py'
    rows=[]
    base.mkdir(exist_ok=True,parents=True)
    for expected,py in zip(('3.10.11','3.12.14'),[os.environ['PY10'],sys.executable]):
        args=[py,'-I','-B','-S','-X','utf8',str(runner),str(z),info['sha256'],str(base)]
        proc=subprocess.run(args,capture_output=True,cwd=base,env=clean_extra(base),timeout=300)
        if proc.returncode:raise RuntimeError(proc.stderr.decode('utf8','replace')[-1350:])
        result=json.loads(proc.stdout)
        assert result['name']==info['name'] and result['python']==expected and result['zip']==info['sha256']
        print('portable',result['name'],expected,result['synthetic_pairs'],result['tokens'],flush=True)
        rows.append(result)
    equal={k:rows[0][k]==rows[1][k] for k in ('coord','full','features','tokens','spans')}
    print('Cross-version',equal,flush=True)
    return dict(utc=now(),test=sha(runner),driver=sha(Path(__file__)),versions=rows,agreement=equal)
if __name__=='__main__':
    if sys.argv[1:]==['dry']:
        for name in ('AG','Q'):
            item=compat63.catalog(name)[0]
            base=OP/'portability'/'dry'/name
            lock(base/'done.json',do(item,compat63.archive(item),base))
    elif sys.argv[1:]==['main']:
        proof,info,z,folder=identity('portability63')
        for key,(meta,p) in [('runtime',(info,z)),('validation',selected()[:2])]:
            if key=='validation' and sha(p)==sha(z):continue
            root=OP/'portability'/key
            if not (root/'done.json').exists():lock(root/'done.json',dict(do(meta,p,root),authority=proof))
    else:raise SystemExit('Choose dry or main')
