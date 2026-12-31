"""Check all fold choices through the isolated compact API, local pipe only."""
import sys,hashlib,json
from pathlib import Path
D=Path(__file__).resolve().parent
assert sys.flags.no_site and sys.flags.isolated and sys.flags.dont_write_bytecode and __debug__
sys.path.insert(0,str(D))
def read(path):return json.loads((D/path).read_bytes())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def digest(x):return hashlib.sha256(json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=False).encode()).hexdigest()
def main():
    for p,h in read('start.json')['inputs'].items():
        assert h==sha(D.parent/p)
    from xeportable import xe64 as rt
    inp=json.load(sys.stdin);pairs=inp['data']
    assert len(pairs)==551
    locked=read('lock.json')
    assert locked['training']==sha(D/'training.json')
    info=read('training.json')['folds'];coord=read('local/coords.json')
    result=read('results.json')
    assert result['local_coords']==sha(D/'local/coords.json') and result['lock']==sha(D/'lock.json')
    menu=read('menu.json')['menu']
    checked=0;exacts=0;single=0;hashes={}
    for scope,cases in coord.items():
        s,part=scope.split('.');assign=[(x-int(part=='C'))%5 for x in inp['splits'][s]]
        models=[]
        for k in range(5):
            label=s+str(k);path=D/'models'/(label+'.json')
            assert info[label]['sha256']==sha(path)
            models.append(read(path))
        results={name:[] for name in cases}
        for i,(doc,a) in enumerate(pairs):
            k=assign[i];model=models[k]
            # All moment and boundary features are independent of the recipe.
            rows=rt.token_rows64(a,doc,theta=model['theta'])
            st=rt.static64(doc,a,tuple((x[0],x[1]) for x in rows))
            feat=rt.features64(st,[x[2] for x in rows])
            shared=rt.state64(feat,model)
            for name,records in cases.items():
                idx=locked['nested'][name[-1]][s][k] if name.startswith('nested') else int(name)
                recipe=menu[idx];h=recipe[0]
                if idx==locked['chosen']['M']:
                    m=dict(model,recipe=recipe,heads=model['heads'] if h==3 else {str(h):model['heads'][str(h)]},centers=model['centers'] if h>=2 else [])
                    z=rt.infer64(doc,a,m)
                    single+=1
                    assert z==rt.decide64(shared,recipe)
                else:z=rt.decide64(shared,recipe)
                checked+=1
                assert z==tuple(map(tuple,records[i]))
                exacts+=1
                results[name].append(z)
        for name,values in results.items():
            hashes[scope+'|'+name]=digest(values)
            assert digest(values)==result['metrics'][scope][name]['coords']
        print('XE',sys.version.split()[0],scope,checked,'matched',file=sys.stderr,flush=True)
    assert checked==exacts and single>=2204
    assert not any(n in sys.modules for n in ('numpy','torch','scipy','sklearn'))
    print(json.dumps(dict(python=sys.version.split()[0],checks=checked,matched=exacts,single=single,digest=digest(hashes),digests=hashes)))
if __name__=='__main__':main()
