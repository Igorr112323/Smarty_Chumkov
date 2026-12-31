"""Describe and verify the projected runtime shapes without invoking the model."""
from pathlib import Path
import sys,hashlib,json,zlib
D=Path(__file__).resolve().parent
assert sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode and __debug__
sys.path.insert(0,str(D))
from checkxgf import projected
def data(value):return json.dumps(value,ensure_ascii=False,sort_keys=True,separators=(',',':')).encode()
def digest(x):return hashlib.sha256(x).hexdigest()
def read(n):return json.loads((D/n).read_bytes())
def sha(n):return digest((D/n).read_bytes())
def description(model,recipe):
    projection=projected(model,recipe)
    out=data(projection)
    kind=0 if recipe[1]<=0 else 1+(recipe[1]-1)//6
    h=(kind-1)%2 if kind else None
    assert set(projection)=={'theta','conditional','heads','hist','whole','recipe','forest','locator'}|({'setpost'} if kind else set())
    assert set(projection['forest'])=={'W'}
    assert projection['locator'][0] is None and projection['locator'][1][1][0] is None
    assert projection['locator'][1][1][1]==model['locator'][1][1][1]
    if kind:assert projection['setpost'][h]==model['setpost'][h] and projection['setpost'][1-h] is None
    return dict(recipe=recipe,shape='XX' if not kind else 'XX+setpost',head=h,sha256_payload=digest(out),
              sha256_with_newline=digest(out+b'\n'),bytes=len(out),compressed_zlib9=len(zlib.compress(out,9)))
def main():
    active=read('complete.json');train=read('training.json');weights=read('full.json');lock=read('lock.json')
    assert sha('start.json')==active['start'] and sha('full.json')==active['models'] and sha('training.json')==lock['training']
    for n,h in read('start.json')['inputs'].items():assert sha(D.parent/n)==h
    cases={};tags={**train['folds'],'full':weights['complete_train']}
    for tag,e in tags.items():
        original='models/'+tag+'.json'
        assert sha(original)==e['sha256'] and e['twice']
        model=read(original)
        cases[tag]={}
        for j in lock['frozen']:
            code='XGF-'+str(j);recipe=lock['definitions'][str(j)]
            if tag=='full':
                assert sha('models/'+code+'.json')==weights['models'][code]
                assert digest(data(dict(model,recipe=recipe))+b'\n')==weights['models'][code]
            cases[tag][code]=description(model,recipe)
        if tag!='full':
            for p in ('M','S'):
                j=lock['nested'][p][tag[:-1]][int(tag[-1])]
                cases[tag]['nested_'+p]=description(model,lock['definitions'][str(j)])
    receipt=data(dict(complete=sha('complete.json'),source=sha('activexgf.py'),projection_code=sha('checkxgf.py'),
        deployed=False,prescription='Encoding and compressed bytes only. Not a ZIP or EXE measurement.',catalog=cases))+b'\n'
    p=D/'active.json'
    if not p.exists():
        with p.open('xb') as f:f.write(receipt)
    assert p.read_bytes()==receipt
    print('XGF projected descriptions',sum(map(len,cases.values())),sha(p))
if __name__=='__main__':main()
