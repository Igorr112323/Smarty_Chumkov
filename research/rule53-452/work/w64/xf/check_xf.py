"""Verify every open C/T decision with the public-style spanver.xf64 API.

Run only through fit_xf.py, with the two training fields in a local pipe.
No training libraries, other packages, input storage or model fitting.
"""
from pathlib import Path
import hashlib, json, sys
if not __debug__:raise RuntimeError('No optimization flags')
HERE=Path(__file__).resolve().parent
LIB=HERE
assert sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode
sys.path.insert(0,str(LIB))

def digest(x):
    return hashlib.sha256(json.dumps(x,sort_keys=True,ensure_ascii=False,allow_nan=False,
                                      separators=(',',':')).encode()).hexdigest()

def sha(path):
    p=HERE/path
    assert p.resolve(strict=True)==p and HERE in p.parents
    return hashlib.sha256(p.read_bytes()).hexdigest()

def read(path):return json.loads((HERE/path).read_bytes())
def main():
    start=read('start.json')
    assert start['inputs']['xf/check_xf.py']==sha('check_xf.py')
    for name,check in start['definition']['package'].items():assert sha('xfportable/'+name)==check
    from xfportable import xf64,product
    assert product.token_rows64 is xf64.token_rows64
    for mod in (xf64,product):
        assert Path(mod.__file__).resolve()==LIB/'xfportable'/(mod.__name__.split('.')[-1]+'.py')
    assert not (LIB/'xfportable/model64.json.z').exists() and not (LIB/'xfportable/entry63.py').exists()
    assert not any(k in sys.modules for k in ('numpy','sklearn','scipy','torch','fitA63','common63','data64'))
    decision=read('lock.json')
    table=read('results.json')
    menu=read('menu.json')['menu']
    training=read('training.json')
    coords=read('local/coords.json')
    splits=read('local/fold-indices.json')['splits']
    assert len(menu)==4774
    assert table['local_coords']==sha('local/coords.json') and table['lock']==sha('lock.json')
    assert decision['training']==sha('training.json') and decision['start']==sha('start.json')
    assert start['menu']==sha('menu.json')
    data=json.load(sys.stdin)
    assert len(data)==551 and all(len(pair)==2 and all(type(s) is str for s in pair) for pair in data)
    tested=equal=calls=0
    proof={}
    for scope,variants in coords.items():
        scheme,part=scope.split('.')
        assign=[(k-int(part=='C'))%5 for k in splits[scheme]]
        proof[scope]={}
        models=[]
        cache={}
        for k in range(5):
            key=scheme+str(k)
            model=read('models/'+key+'.json')
            assert digest(model)==training['fits'][key]['sha']
            models.append(model)
        for label,expected in variants.items():
            ids=decision['nested'][label.split('_',1)[1]][scheme] if label.startswith('nested_') else [int(label)]*5
            assert len(ids)==5
            applied=[dict(m,recipe=menu[j]) for m,j in zip(models,ids,strict=True)]
            output=[]
            for i,(doc,answer) in enumerate(data):
                key=i,assign[i],ids[assign[i]]
                if key not in cache:
                    cache[key]=xf64.infer64(doc,answer,applied[assign[i]])
                    calls+=1
                z=cache[key]
                tested+=1
                assert type(z) is tuple and all(type(t) is tuple and 0<=t[0]<=t[1]<len(answer) for t in z)
                assert z==tuple(map(tuple,expected[i])),(scope,label,'coordinate mismatch')
                equal+=1
                output.append(z)
            d=digest(output)
            assert d==table['metrics'][scope][label]['coords']
            proof[scope][label]=dict(sha=d,matched=len(output))
    assert tested==equal==551*4*(len(decision['frozen'])+2)
    assert set(proof)=={'v7.C','v7.T','gkf.C','gkf.T'}
    assert not any(key.endswith('.entry63') or key=='entry63' for key in sys.modules)
    assert product._load.cache_info().misses==0
    print(json.dumps(dict(python=sys.version.split()[0],runtime=sha('xf64.py'),rows=len(data),tested=tested,
                          equal=equal,unique_calls=calls,coordinates=digest(proof),groups=proof,
                          relative_imports=True,transport=start['definition']['package']),sort_keys=True))
if __name__=='__main__':main()
