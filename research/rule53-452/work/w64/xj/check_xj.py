"""Standard library XJ portability proof. Text only through an anonymous local pipe."""
import sys,json,hashlib
from pathlib import Path
D=Path(__file__).resolve().parent
assert __debug__ and sys.flags.no_site and sys.flags.isolated and sys.dont_write_bytecode
sys.path.insert(0,str(D))
def read(p):return json.loads((D/p).read_bytes())
def sha(p):return hashlib.sha256((D/p).read_bytes()).hexdigest()
def digest(q):return hashlib.sha256(json.dumps(q,sort_keys=True,separators=(',',':'),ensure_ascii=False,allow_nan=False).encode()).hexdigest()
def check():
    start=read('start.json')
    for p,h in start['inputs'].items():
        assert sha(D.parent/p)==h,p
    from xjportable import product,xj64,sem64
    assert product.token_rows64 is xj64.token_rows64 and sem64.inspect64 is xj64.inspect64
    assert not (D/'xjportable/model64.json.z').exists() and not (D/'xjportable/entry63.py').exists()
    assert not any(p in sys.modules for p in ('numpy','scipy','torch','data64','sklearn','common63'))
    trains=read('training.json')['fits'];decision=read('lock.json');report=read('results.json')
    menu=read('menu.json')['menu'];coords=read('local/coords.json')
    splits=read('local/fold-indices.json')['splits']
    assert report['lock']==sha('lock.json') and report['local_coords']==sha('local/coords.json')
    assert decision['training']==sha('training.json') and decision['start']==sha('start.json')
    assert start['menu']==sha('menu.json') and len(menu)==8280
    corpus=json.load(sys.stdin)
    assert len(corpus)==551 and all(len(p)==2 and all(type(s) is str for s in p) for p in corpus)
    tested=equal=calls=0;proof={}
    for scope,variants in coords.items():
        scheme,part=scope.split('.')
        models=[]
        for k in range(5):
            name=scheme+str(k)
            model=read('models/'+name+'.json')
            assert digest(model)==trains[name]['sha'] and sha('models/'+name+'.json')==trains[name]['sha256']
            models.append(model)
        predicted={t:[] for t in variants}
        for i,(doc,answer) in enumerate(corpus):
            k=(splits[scheme][i]-int(part=='C'))%5
            model=models[k];states={}
            rows=product.token_rows64(answer,doc,theta=model['theta'])
            data=xj64.features64(doc,answer,rows)
            for label,expected in variants.items():
                j=decision['nested'][label[-1]][scheme][k] if label.startswith('nested_') else int(label)
                r=menu[j];mode=r[0];key=str(mode)
                if key not in states:states[key]=xj64.state64(data,model['heads'][key],mode)
                intervals=xj64.choose64(states[key],r)
                tested+=1
                assert all(type(a) is int and type(b) is int and 0<=a<=b<len(answer) for a,b in intervals)
                assert intervals==tuple(map(tuple,expected[i]))
                equal+=1
                if label==str(decision['chosen']['M']):
                    release=dict(model,recipe=r,heads={key:model['heads'][key]})
                    assert xj64.infer64(doc,answer,release)==intervals
                    calls+=1
                predicted[label].append(intervals)
        for label,seq in predicted.items():
            proof[scope+'|'+label]=digest(seq)
            assert digest(seq)==report['metrics'][scope][label]['coords']
        print('portable',sys.version.split()[0],scope,tested,calls,file=sys.stderr,flush=True)
    assert equal==tested==2204*(len(decision['frozen'])+2) and calls==2204
    print(json.dumps(dict(python=sys.version.split()[0],tested=tested,equal=equal,calls=calls,coordinates=digest(proof),
                          runtime=sha('xj64.py'),rows=len(corpus),isolated=True,proof=proof)))
if __name__=='__main__':check()
