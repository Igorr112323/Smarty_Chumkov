"""Independent XN fold replay in a fresh isolated interpreter per Python ABI."""
from pathlib import Path
import sys,hashlib,json
D=Path(__file__).resolve().parent
assert sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode and __debug__
sys.path.insert(0,str(D/'transport'))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p):return json.loads((D/p).read_bytes())
def digest(x):
    return hashlib.sha256(json.dumps(x,sort_keys=True,ensure_ascii=False,separators=(',',':')).encode()).hexdigest()
def main():
    for f,h in read('start.json')['inputs'].items():assert sha(D.parent/f)==h
    from spanver import xn64 as rt
    assert Path(rt.__file__).resolve()==D/'transport/spanver/xn64.py'
    menu=read('menu.json')['menu'];dec=read('lock.json')
    records=read('results.json');trained=read('training.json')['folds']
    assert sha(D/'lock.json')==records['lock'] and sha(D/'training.json')==dec['training']
    expected=read('local/coords.json')
    assert sha(D/'local/coords.json')==records['local_coords']
    payload=json.load(sys.stdin);data=payload['data']
    assert len(data)==551 and len(payload['splits'])==2
    output={};count=direct=0
    for label,choices in expected.items():
        s,part=label.split('.')
        models=[]
        for k in range(5):
            tag=s+str(k);p=D/'models'/(tag+'.json')
            assert sha(p)==trained[tag]['sha256']
            models.append(read(p))
        predicted={j:[] for j in choices}
        for i,(doc,answer) in enumerate(data):
            k=(payload['splits'][s][i]-int(part=='C'))%5
            m=models[k]
            def recipe_for(j):return menu[dec['nested'][j[-1]][s][k] if j.startswith('nested') else int(j)]
            modes=sorted({recipe_for(j)[-1] for j in choices})
            profiles,op=rt.generate64(answer,rt.prep64(doc,answer),m,modes)
            for j,ex in choices.items():
                q=dec['nested'][j[-1]][s][k] if j.startswith('nested') else int(j)
                recipe=menu[q]
                values=rt.decide64(profiles,op,recipe)
                if j==str(dec['chosen']['M']):
                    assert rt.infer64(doc,answer,dict(m,recipe=recipe))==values
                    direct+=1
                assert tuple(map(tuple,ex[i]))==values
                predicted[j].append(values)
                count+=1
        for j,p in predicted.items():
            output[label+'|'+j]=digest(p)
            assert digest(p)==records['metrics'][label][j]['coords']
        print('XN',sys.version.split()[0],label,count,'verified',file=sys.stderr,flush=True)
    assert direct==2204 and not any(t in sys.modules for t in ('numpy','torch','scipy','sklearn'))
    print(json.dumps(dict(python=sys.version.split()[0],equal=count,tested=count,direct=direct,coordinates=digest(output),details=output)))
if __name__=='__main__':main()
