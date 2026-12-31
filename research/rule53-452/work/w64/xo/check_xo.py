"""Isolated replay of every XO policy. Receives two train strings per item by stdin."""
import sys
import json
import hashlib
from pathlib import Path
P=Path(__file__).resolve().parent
assert __debug__ and sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode
sys.path.insert(0,str(P/'transport'))

def sha(p):
    return hashlib.sha256((P/p).read_bytes()).hexdigest()

def load(p):
    return json.loads((P/p).read_bytes())

def digest(o):
    return hashlib.sha256(json.dumps(o,sort_keys=True,ensure_ascii=False,separators=(',',':')).encode()).hexdigest()

def run():
    start=load('start.json')
    for key,h in start['inputs'].items():assert sha(P.parent/key)==h
    from spanver import xo64 as rt
    assert Path(rt.__file__).resolve()==P/'transport/spanver/xo64.py'
    menu=load('menu.json')['menu'];locked=load('lock.json')
    payload=json.load(sys.stdin)
    source=payload['data'];splits=payload['splits']
    assert len(source)==551 and set(splits)=={'v7','gkf'}
    training=load('training.json')['folds'];result=load('results.json')
    assert sha('menu.json')==start['menu'] and sha('start.json')==locked['start']
    assert sha('lock.json')==result['lock'] and sha('training.json')==locked['training']
    assert sha('local/coords.json')==result['local_coords']
    coords=load('local/coords.json')
    full=load('full.json');trained=load('models/full.json')
    assert full['results']==sha('results.json') and sha('models/full.json')==full['complete_train']['sha256']
    for j in locked['frozen']:
        key='XO-'+str(j);file='models/'+key+'.json'
        assert sha(file)==full['models'][key]
        assert digest(load(file))==digest(rt.active_model(trained,menu[j]))
    count=direct=compact=0;checks={}
    for label,expected in sorted(coords.items()):
        scheme,part=label.split('.')
        out={j:[] for j in expected}
        models=[]
        for k in range(5):
            tag=scheme+str(k);file='models/'+tag+'.json'
            assert sha(file)==training[tag]['sha256']
            models.append(load(file))
        for i,(d,a) in enumerate(source):
            k=(splits[scheme][i]-int(part=='C'))%5
            m=models[k]
            pairs,op=rt.prep64(d,a)
            samples=[(rt.xm.sample64(a,pair,e,m),obs) for pair,e,obs in pairs]
            profiles=[rt.profile64(t,m) for t in samples]
            for j,records in expected.items():
                idx=locked['nested'][j[-1]][scheme][k] if j.startswith('nested') else int(j)
                recipe=menu[idx]
                values=rt.decide64(profiles,op,recipe)
                small=rt.active_model(m,recipe)
                reduced=rt.xm.sem_apply(sum((rt.one64(t,small) for t in samples),()),op)
                assert values==reduced
                compact+=1
                if j==str(locked['chosen']['M']):
                    assert rt.infer64(d,a,small)==values
                    direct+=1
                assert tuple(map(tuple,records[i]))==values
                out[j].append(values)
                count+=1
        for j,pred in out.items():
            assert digest(pred)==result['metrics'][label][j]['coords']
            checks[label+'|'+j]=digest(pred)
        print('XO isolated',sys.version.split()[0],label,count,'ok',file=sys.stderr,flush=True)
    assert not any(q in sys.modules for q in ('numpy','scipy','sklearn','torch'))
    assert count==compact==2204*(len(locked['frozen'])+2) and direct==2204
    print(json.dumps(dict(python=sys.version.split()[0],coordinates=digest(checks),equal=count,
                      tested=count,compact=compact,direct=direct,details=checks)))
if __name__=='__main__':run()
