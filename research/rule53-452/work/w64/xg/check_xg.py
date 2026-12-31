"""Verify all chosen outputs with stand-alone XG and an isolated standard library."""
import sys,hashlib,json,os,re
from pathlib import Path
if not __debug__:raise RuntimeError('Use Python without -O')
base=Path(__file__).resolve().parent
assert base==Path('F:/Smarty_Chumkov_work/work/w64/xg')
sys.path.insert(0,str(base))
import xg64 as rt

def read(name):return json.loads((base/name).read_bytes())
def sha(name):return hashlib.sha256((base/name).read_bytes()).hexdigest()
def encoded(x):
    return json.dumps(x,sort_keys=True,ensure_ascii=False,separators=(',',':'),allow_nan=False).encode()
def digest(x):return hashlib.sha256(encoded(x)).hexdigest()
def store(name,data):
    target=base/name
    assert target.parent==base and target.resolve()==target
    if target.exists():assert target.read_bytes()==data
    else:
        with target.open('xb') as f:
            assert f.write(data)==len(data)
            f.flush()
            os.fsync(f.fileno())
    assert target.read_bytes()==data

def main():
    version=sys.version.split()[0]
    assert version in ('3.10.11','3.12.14')
    assert sys.flags.no_site and sys.flags.isolated and not sys.stdin.isatty()
    assert Path(rt.__file__).resolve()==base/'xg64.py'
    assert not {'numpy','scipy','scikit','sklearn','torch'}&sys.modules.keys()
    start=read('start.json')
    assert start['scripts']['xg64.py']==sha('xg64.py')
    assert start['scripts']['check_xg.py']==sha('check_xg.py')
    lock=read('lock.json')
    table=read('results.json')
    menu=read('menu.json')['menu']
    groups=read('local/fold-indices.json')['splits']
    coords=read('local/coords.json')
    training=read('training.json')
    data=json.loads(sys.stdin.buffer.read().decode('utf-8-sig'))
    assert len(data)==551 and table['local_coords']==sha('local/coords.json')
    assert table['lock']==sha('lock.json') and lock['training']==sha('training.json')
    assert lock['menu']==sha('menu.json') and lock['start']==sha('start.json')
    tested=equal=direct=0
    proof={}
    for scope,variants in coords.items():
        scheme,side=scope.split('.')
        folds=[(k-int(side=='C'))%5 for k in groups[scheme]]
        keys=list(variants)
        idx=keys.index(str(lock['chosen']['M']))
        models=[]
        recipes=[]
        for k in range(5):
            key=scheme+str(k)
            model=read('models/'+key+'.json')
            assert digest(model)==training['fits'][key]['sha']
            models.append(model)
            rows=[]
            for label in keys:
                ids=lock['nested'][label.split('_',1)[1]][scheme] if label.startswith('nested') else [int(label)]*5
                assert ids==table['metrics'][scope][label]['options']
                rows.append(menu[ids[k]])
            recipes.append(rows)
        out={label:[] for label in keys}
        for i,(doc,answer) in enumerate(data):
            k=folds[i]
            preds,channels=rt.infer_many64(doc,answer,models[k],recipes[k])
            assert len(channels)==len(re.findall(r'\S+',answer)) and all(len(x)==5 for x in channels)
            for label,values in zip(keys,preds,strict=True):
                tested+=1
                assert all(type(x) is int and type(y) is int and 0<=x<=y<len(answer) for x,y in values)
                assert values==tuple(map(tuple,variants[label][i])),(scope,label,k,'coordinate mismatch')
                out[label].append(values)
                equal+=1
            recipe=recipes[k][idx]
            head=str(recipe[0])
            compact=dict(models[k],heads={head:models[k]['heads'][head]},recipe=recipe)
            assert rt.infer64(doc,answer,compact)==preds[idx]
            direct+=1
        proof[scope]={}
        for label in keys:
            d=digest(out[label])
            assert d==table['metrics'][scope][label]['coords']
            proof[scope][label]=dict(sha=d,matched=len(out[label]))
        print('XG standalone verified',version,scope,equal,direct,flush=True)
    assert tested==equal==551*4*(len(lock['frozen'])+2)
    assert direct==551*4 and set(proof)=={'v7.C','v7.T','gkf.C','gkf.T'}
    full=read('full.json')
    for key,info in full['models'].items():
        model=read('models/'+key+'.json')
        assert digest(model)==info['sha']
        assert model['recipe']==menu[info['index']]
        assert digest(model['heads'])==info['numerical'] and digest(model['scales'])==info['scales']
        assert len(model['heads'])==1
    summary=dict(python=version,rows=len(data),tested=tested,equal=equal,public_calls=direct,results=proof,
                 runtime=sha('xg64.py'),coordinates=digest(proof),isolated=True)
    store('standalone-'+version+'.json',encoded(summary))
    print('XG standalone complete',version,tested,direct,flush=True)
if __name__=='__main__':main()
