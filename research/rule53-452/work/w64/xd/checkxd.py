"""Standalone XD with isolated standard library and raw train fields via pipe."""
from pathlib import Path
import sys,hashlib,json
home=Path(__file__).resolve().parent
sys.path.insert(0,str(home/'transport'))
assert __debug__ and sys.flags.no_site and sys.flags.isolated and sys.dont_write_bytecode
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p):return json.loads((home/p).read_bytes())
def digest(x):
    return hashlib.sha256(json.dumps(x,sort_keys=True,ensure_ascii=False,separators=(',',':')).encode()).hexdigest()
def main():
    files=read('start.json')['inputs']
    for p,h in files.items():assert sha(home.parent/p)==h,p
    from spanver import xd64
    data=json.load(sys.stdin)
    assert len(data)==551 and all(len(p)==2 for p in data)
    folds=read('../xs/local/fold-indices.json')['splits']
    report=read('results.json')
    coords=read('local/coords.json')
    assert report['local_coords']==sha(home/'local/coords.json')
    assert sha(home/'lock.json')==report['lock']
    count=passed=0;results={}
    for scope,trials in coords.items():
        scheme,side=scope.split('.')
        p=[(k-int(side=='C'))%5 for k in folds[scheme]]
        for trial,expected in trials.items():
            models=[]
            for k,h in enumerate(report['models'][trial+'|'+scheme]):
                name=home/'models'/(scheme+str(k)+'-'+trial+'.json')
                assert h==sha(name)
                models.append(read(name))
            test=[]
            for i,(doc,answer) in enumerate(data):
                out=xd64.infer64(doc,answer,models[p[i]])
                assert out==tuple(map(tuple,expected[i]))
                count+=1;passed+=1;test.append(out)
            assert digest(test)==report['metrics'][scope][trial]['coords']
            results[scope+'|'+trial]=digest(test)
        print(sys.version.split()[0],scope,count,file=sys.stderr,flush=True)
    assert not any(v in sys.modules for v in ('numpy','scipy','sklearn','torch'))
    print(json.dumps(dict(python=sys.version.split()[0],count=count,matched=passed,coordinates=digest(results),hashes=results)))
if __name__=='__main__':main()
