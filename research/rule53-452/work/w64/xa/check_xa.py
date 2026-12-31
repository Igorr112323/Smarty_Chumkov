"""Independent, isolated, standard-library equivalence verification on supplied open text only."""
from pathlib import Path
import sys,hashlib,json,re
if not __debug__:raise RuntimeError('Assertions must be enabled')
base=Path(__file__).resolve().parent
sys.path.insert(0,str(base))
import xa64

def read(name):return json.loads((base/name).read_bytes())
def sha(name):return hashlib.sha256((base/name).read_bytes()).hexdigest()
def digest(data):
    return hashlib.sha256(json.dumps(data,sort_keys=True,ensure_ascii=False,separators=(',',':'),allow_nan=False).encode()).hexdigest()
def main():
    assert sys.flags.no_site and sys.flags.isolated
    assert Path(xa64.__file__).resolve()==base/'xa64.py'
    assert not any(s in sys.modules for s in ['numpy','sklearn','scipy','torch'])
    start=read('start.json')
    assert start['scripts']['xa64.py']==sha('xa64.py')
    assert start['scripts']['check_xa.py']==sha('check_xa.py')
    lock=read('lock.json')
    table=read('results.json')
    menu=read('menu.json')['menu']
    groups=read('local/fold-indices.json')['splits']
    coords=read('local/coords.json')
    training=read('training.json')
    data=json.load(sys.stdin)
    assert len(data)==551 and table['local_coords']==sha('local/coords.json')
    assert table['lock']==sha('lock.json') and lock['training']==sha('training.json')
    assert lock['menu']==sha('menu.json') and lock['start']==sha('start.json')
    tested=equal=0
    proof={}
    for scope,variants in coords.items():
        scheme,side=scope.split('.')
        folds=[(k-int(side=='C'))%5 for k in groups[scheme]]
        models=[]
        for k in range(5):
            key=scheme+str(k)
            model=read('models/'+key+'.json')
            assert digest(model)==training['fits'][key]['sha']
            models.append(model)
        proof[scope]={}
        for key,expected in variants.items():
            ids=lock['nested'][key.split('_',1)[1]][scheme] if key.startswith('nested') else [int(key)]*5
            assert ids==table['metrics'][scope][key]['options']
            results=[]
            for i,(doc,answer) in enumerate(data):
                k=folds[i]
                model=dict(models[k],recipe=menu[ids[k]])
                values=xa64.infer64(doc,answer,model)
                tested+=1
                assert all(type(x) is int and type(y) is int and 0<=x<=y<len(answer) for x,y in values)
                assert values==tuple(map(tuple,expected[i])),(scope,key,k,'coordinate mismatch')
                results.append(values)
                equal+=1
            d=digest(results)
            assert d==table['metrics'][scope][key]['coords']
            proof[scope][key]=dict(sha=d,matched=len(results))
    assert tested==equal==551*4*(len(lock['frozen'])+2)
    assert {k for k in proof}=={'v7.C','v7.T','gkf.C','gkf.T'}
    full=read('full.json')
    for key,info in full['models'].items():
        model=read('models/'+key+'.json')
        assert digest(model)==info['sha']
        assert model['recipe']==menu[info['index']]
    print(json.dumps(dict(python=sys.version.split()[0],rows=len(data),tested=tested,equal=equal,
            results=proof,runtime=sha('xa64.py'),coordinates=digest(proof),isolated=True),sort_keys=True))
if __name__=='__main__':main()
