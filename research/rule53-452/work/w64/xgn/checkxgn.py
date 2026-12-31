"""XGN isolated standard-library C/T and deployment-path consistency check."""
import hashlib,json,sys
from pathlib import Path
D=Path(__file__).resolve().parent
assert __debug__ and sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode
sys.path.insert(0,str(D/'core'))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read(rel):return json.loads((D/rel).read_bytes())
def digest(x):
    return hashlib.sha256(json.dumps(x,sort_keys=True,ensure_ascii=False,separators=(',',':')).encode('utf8')).hexdigest()
def guard(seq,recipe):
    from spanver import xgn64 as rt
    tag,axis,k,alpha,e,policy,geo=recipe
    if tag<0:return True
    for p in seq:
        prev=p[0][5-tag]
        result=rt.decide_one(p,recipe)
        if p[1] is None or len(prev)>1:assert result==prev
        if policy==0:assert not prev or result
        if policy==2:assert prev or not result
        if policy==3:assert bool(result)==bool(prev)
        if prev and result and geo in (0,1,3):assert result==prev
        if result and not prev and geo==0:assert result==p[1][0]
    return True
def main():
    start=read('start.json')
    for f,h in start['inputs'].items():assert sha(D.parent/f)==h
    from spanver import xgn64 as rt
    assert Path(rt.__file__).resolve()==D/'core/spanver/xgn64.py'
    menu=read('menu.json')['menu'];lock=read('lock.json')
    results=read('results.json');training=read('training.json')['folds']
    assert sha(D/'lock.json')==results['lock'] and sha(D/'training.json')==lock['training']
    assert sha(D/'local/coords.json')==results['local_coords'] and sha(D/'menu.json')==start['menu']
    expected=read('local/coords.json')
    feed=json.load(sys.stdin);data=feed['data']
    assert len(data)==551 and len(feed['splits'])==2
    assert feed['splits']==read('local/fold-indices.json')['splits']
    storage=[rt.prep64(d,a) for d,a in data]
    answers={};count=direct=0
    for label,variants in expected.items():
        scheme,role=label.split('.')
        models=[]
        for k in range(5):
            tag=scheme+str(k);f=D/'models'/(tag+'.json')
            assert sha(f)==training[tag]['sha256'] and training[tag]['twice']
            m=read(f)
            assert 'teacher' not in m
            models.append(m)
        pred={j:[] for j in variants}
        for i,(d,a) in enumerate(data):
            k=(feed['splits'][scheme][i]-int(role=='C'))%5
            model=models[k]
            profiles,op=rt.generate64(a,storage[i],model)
            for j,ex in variants.items():
                idx=lock['nested'][j[-1]][scheme][k] if j.startswith('nested') else int(j)
                recipe=menu[idx]
                out=rt.decide64(profiles,op,recipe)
                assert tuple(map(tuple,ex[i]))==out
                assert guard(profiles,recipe)
                if j==str(lock['chosen']['M']):
                    assert rt.infer64(d,a,dict(model,recipe=recipe))==out
                    direct+=1
                pred[j].append(out);count+=1
        for j,coords in pred.items():
            answers[label+'|'+j]=digest(coords)
            assert digest(coords)==results['metrics'][label][j]['coords']
        print('XGN',sys.version.split()[0],label,count,'verified',file=sys.stderr,flush=True)
    assert direct==2204 and count==2204*(len(lock['frozen'])+2)
    assert not any(t in sys.modules for t in ('numpy','torch','scipy','sklearn'))
    print(json.dumps(dict(python=sys.version.split()[0],equal=count,tested=count,direct=direct,
               coordinates=digest(answers),policy_verified=count,details=answers)))
if __name__=='__main__':main()
