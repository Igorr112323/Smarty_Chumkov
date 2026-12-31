"""Direct isolated checks of every final and nested C/T decision.
All inputs are raw open training strings transmitted by a local pipe.
"""
from pathlib import Path
import sys,hashlib,json
D=Path(__file__).resolve().parent
assert sys.flags.no_site and sys.flags.isolated and sys.flags.dont_write_bytecode and __debug__
sys.path.insert(0,str(D))
def read(p):return json.loads((D/p).read_bytes())
def sha(p):return hashlib.sha256((D/p).read_bytes()).hexdigest()
def digest(x):return hashlib.sha256(json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=False,allow_nan=False).encode()).hexdigest()
def main():
    begin=read('start.json')
    for name,h in begin['definition']['package'].items():assert sha('xkportable/'+name)==h
    for name in ('xk64.py','check_xk.py','fit_xk.py','xk_loss.py'):
        assert any(p.endswith('/'+name) and '/xkportable/' not in p and h==sha(name) for p,h in begin['inputs'].items())
    from xkportable import xk64 as rt
    from xkportable import product
    assert rt.token_rows64 is product.token_rows64
    assert Path(rt.__file__).resolve()==D/'xkportable/xk64.py'
    assert Path(product.__file__).resolve()==D/'xkportable/product.py'
    pairs=json.load(sys.stdin)
    assert len(pairs)==551 and all(len(pair)==2 and all(type(t)is str for t in pair) for pair in pairs)
    folds=read('local/fold-indices.json')['splits']
    lock=read('lock.json');menu=read('menu.json')['menu']
    result=read('results.json');coords=read('local/coords.json')
    train=read('training.json')['folds']
    assert sha('menu.json')==begin['menu'] and sha('start.json')==lock['start']
    assert lock['training']==sha('training.json')
    assert result['lock']==sha('lock.json') and result['local_coords']==sha('local/coords.json')
    hashes={};equal=count=called=0
    for scope,runs in coords.items():
        scheme,side=scope.split('.');assign=[(p-int(side=='C'))%5 for p in folds[scheme]]
        models={}
        for k in range(5):
            tag=scheme+str(k);path='models/'+tag+'.json'
            assert sha(path)==train[tag]['sha256']
            models[k]=read(path)
        got={trial:[] for trial in runs}
        for i,(doc,answer) in enumerate(pairs):
            k=assign[i];model=models[k]
            cache={}
            for trial in runs:
                j=lock['nested'][trial[-1]][scheme][k] if trial.startswith('nested') else int(trial)
                if j not in cache:
                    recipe=menu[j];head=str(recipe[0])
                    m=dict(model,heads={head:model['heads'][head]},recipe=recipe)
                    cache[j]=rt.infer64(doc,answer,m)
                    called+=1
                out=cache[j];count+=1
                assert out==tuple(map(tuple,runs[trial][i]))
                assert all(type(a)==type(b)==int and 0<=a<=b<len(answer) for a,b in out)
                assert all(a[1]<b[0] for a,b in zip(out,out[1:]))
                equal+=1;got[trial].append(out)
        for trial,observed in got.items():
            h=digest(observed)
            assert h==result['metrics'][scope][trial]['coords']
            hashes[scope+'|'+trial]=h
        print('XK',sys.version.split()[0],scope,equal,called,file=sys.stderr,flush=True)
    assert count==4*len(pairs)*(len(lock['frozen'])+2) and count==equal
    assert not any(k in sys.modules for k in ('numpy','scipy','sklearn','torch','xk_loss','common63','data64','flow64'))
    print(json.dumps(dict(python=sys.version.split()[0],tested=count,equal=equal,invocations=called,repeats=count-called,
        rows=len(pairs),isolated=True,runtime=sha('xk64.py'),coordinates=digest(hashes),results=hashes)))
if __name__=='__main__':main()
