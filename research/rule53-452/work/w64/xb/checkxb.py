"""Replay all XB open folds in clean CPython workers without reading any data split except train."""
from pathlib import Path
import sys,os,json,hashlib
D=Path(__file__).resolve().parent
def jread(path):return json.loads(path.read_bytes())
def hx(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def child():
    assert sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode and __debug__
    kit=Path(os.environ['KIT63'])
    sys.path[:0]=[str(D),str(kit/'source/compact')]
    import xb64
    from spanver.entry63 import tokens
    inp=json.loads(sys.stdin.buffer.read())
    rows=inp['pairs']
    assert len(rows)==551
    lock=jread(D/'lock.json')
    menu=jread(D/'menu.json')['menu']
    exp=jread(D/'local/coords.json')
    log=jread(D/'training.json')
    assert jread(D/'results.json')['local_coords']==hx(D/'local/coords.json')
    assert jread(D/'start.json')['inputs']['xb/xb64.py']==hx(D/'xb64.py')
    out={}
    for scheme,fold in inp['schemes'].items():
        models={}
        for k in range(5):
            name=scheme+str(k);q=D/'models'/(name+'.json')
            assert hx(q)==log['folds'][name]['sha256']
            models[k]=jread(q)
        for side in ('C','T'):
            name=scheme+'.'+side
            total=0
            for i,(doc,ans) in enumerate(rows):
                k=(fold[i]-int(side=='C'))%5
                model=models[k]
                active=[(v['start'],v['end'],v['features']) for v in tokens(ans,doc,model['theta'])]
                for lab in exp[name]:
                    idx=lock['nested'][lab[-1]][scheme][k] if lab.startswith('nested_') else int(lab)
                    recipe=menu[idx]
                    cfg=dict(theta=model['theta'],recipe=recipe)
                    for unit in ('g','l'):
                        cfg[unit]={a:m for a,m in model[unit].items() if a in recipe[0]}
                    got=xb64.infer_rows64(doc,ans,cfg,active)
                    assert got==tuple(map(tuple,exp[name][lab][i])),(name,lab,i)
                    total+=1
            out[name]=total
            print(sys.version.split()[0],name,total,'exact matches',file=sys.stderr,flush=True)
    print(json.dumps(dict(version=sys.version.split()[0],counts=out,total=sum(out.values()),input_code=hx(D/'xb64.py'),token_code=hx(kit/'source/compact/spanver/entry63.py'))))
def launch():
    sys.path.insert(0,str(D.parent))
    from flow64 import source_train,lock,jbytes,now,sha
    import subprocess
    g,_,_,splits,_,_=source_train()
    task=jbytes(dict(schemes=splits,pairs=[(r['document_text'],r['model_output']) for r in g]))
    evidence={}
    for exe,version in [(os.environ['PY10'],'3.10.11'),(sys.executable,'3.12.14')]:
        raw=subprocess.check_output([exe,'-I','-B','-S','-X','utf8',str(Path(__file__).resolve()),'child'],input=task)
        info=json.loads(raw); assert info['version']==version and info['total']==551*4*9
        evidence[version]=info
        lock(D/'proof'/(version+'.json'),dict(utc=now(),rec=info,check=sha(Path(__file__)),executable=sha(Path(exe))))
    lock(D/'complete.json',dict(utc=now(),workers=evidence,results=sha(D/'results.json'),full=sha(D/'full.json'),check=sha(Path(__file__)),match=True))
    print('XB verified',sha(D/'complete.json'))
if __name__=='__main__':child() if 'child' in sys.argv else launch()
