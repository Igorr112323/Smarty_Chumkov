"""Cross-check the already measured Q-18651 baseline. Only local open aggregates."""
from pathlib import Path
import json,hashlib,time
if not __debug__:raise RuntimeError('Assertions required')
BASE=Path(__file__).resolve().parent.parent
XS=BASE.parent/'xs'
assert BASE.name=='xf' and BASE.parent.name=='w64'
def read(folder,name):
    path=folder/name
    assert path.resolve(strict=True)==path and folder in path.parents
    return json.loads(path.read_bytes())
def checksum(folder,name):
    path=folder/name
    assert path.resolve(strict=True)==path and folder in path.parents
    return hashlib.sha256(path.read_bytes()).hexdigest()
def check():
    assert checksum(XS,'results.json')=='d2754385a1ee2e7cd45dceb378816bd2a454d0df8525a1b11ea7d9cfa97be1d9'
    assert checksum(XS,'complete.json')=='d02522c2e75682708e3df3f162f0121d20ea7569605e70130bc36b8dac339bc0'
    xs=read(XS,'start.json')
    xf=read(BASE,'start.json')['definition']
    for key in ('git','base','train','other','versions','evaluator'):assert xs[key]==xf[key]
    assert checksum(XS,'local/fold-indices.json')==checksum(BASE,'local/fold-indices.json')
    groups={}
    for name in [s+str(k) for s in ['v7','gkf'] for k in range(5)]+['full']:
        file='proof/'+name+'.json'
        x=read(XS,file)
        y=read(BASE,file)
        for key in ('theta','indices','language','repeat_exact'):assert x[key]==y[key]
        groups[name]=dict(theta=y['theta'],indices=y['indices'])
    q=read(XS,'results.json')
    assert q['Q_exact']==2204
    fixed=read(XS,'menu.json')['menu'][833]
    assert fixed==[0,0,0.,0.,None,-1] and xs['q_recipe']==[1,3,3,.7,.25,3]
    summary={}
    for scope,entries in q['metrics'].items():
        record=entries['833']
        assert [sum(z) for z in zip(*record['folds'],strict=True)]==record['total']
        summary[scope]={k:record[k] for k in ['folds','total','passed_folds']}
    out=dict(name='Q-18651',source='xs/XS-833',recipe=xs['q_recipe'],Q_exact=q['Q_exact'],
             theta=groups,data=xf['train'],splits=checksum(BASE,'local/fold-indices.json'),
             model=checksum(XS,'models/XS-833.json'),source_results=checksum(XS,'results.json'),
             local_results=checksum(BASE,'results.json'),metrics=summary,levels=q['levels'])
    data=json.dumps(out,sort_keys=True,ensure_ascii=False,allow_nan=False,separators=(',',':')).encode()
    path=BASE/'audit'/'baseline.json'
    if path.exists():assert path.read_bytes()==data
    else:
        with path.open('xb') as f:assert f.write(data)==len(data)
    print('Q-18651 matched 10 folds and full theta with identical approved data, evaluator and versions.')
    print('Baseline source and verification',checksum(BASE,'audit/baseline.json'))
if __name__=='__main__':check()
