"""Describe and verify the projected runtime shapes without invoking the model."""
from pathlib import Path
import sys,hashlib,json,zlib
D=Path(__file__).resolve().parent
assert sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode and __debug__
sys.path.insert(0,str(D))
from checkxgi import projected
def data(value):return json.dumps(value,ensure_ascii=False,sort_keys=True,separators=(',',':')).encode()
def digest(x):return hashlib.sha256(x).hexdigest()
def read(n):return json.loads((D/n).read_bytes())
def sha(n):return digest((D/n).read_bytes())
def description(model,recipe):
    projection=projected(model,recipe)
    out=data(projection)
    c,k=recipe[:2]
    used=k if c>=0 else None
    switch=k>=2 if c<0 else c==1
    assert set(projection)=={'theta','conditional','heads','hist','whole','recipe','forest','xx'}|({'joint'} if used is not None else set())|({'switch'} if switch else set())
    assert set(projection['forest'])=={'W'} and set(projection['heads'])=={'E','H','R'}
    assert projection['xx'][0]==model['locator'][1][0] and projection['xx'][1]==model['locator'][1][1][1]
    if used is not None:
        assert projection['joint']=={str(k):model['joint'][str(k)]}
    if switch:assert projection['switch']==model['xz'][1]
    return dict(recipe=recipe,shape=('XX' if not switch else 'XX+XZ')+('+joint' if used is not None else ''),head=used,
              sha256_payload=digest(out),sha256_with_newline=digest(out+b'\n'),bytes=len(out),compressed_zlib9=len(zlib.compress(out,9)))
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
            code='XGI-'+str(j);recipe=lock['definitions'][str(j)]
            if tag=='full':
                assert sha('models/'+code+'.json')==weights['models'][code]
                assert digest(data(dict(model,recipe=recipe))+b'\n')==weights['models'][code]
            cases[tag][code]=description(model,recipe)
        if tag!='full':
            for p in ('M','S'):
                j=lock['nested'][p][tag[:-1]][int(tag[-1])]
                cases[tag]['nested_'+p]=description(model,lock['definitions'][str(j)])
    receipt=data(dict(complete=sha('complete.json'),source=sha('activexgi.py'),projection_code=sha('checkxgi.py'),
        deployed=False,prescription='Encoding and compressed bytes only. Not a ZIP or EXE measurement.',catalog=cases))+b'\n'
    p=D/'active.json'
    if not p.exists():
        with p.open('xb') as f:f.write(receipt)
    assert p.read_bytes()==receipt
    print('XGI projected descriptions',sum(map(len,cases.values())),sha(p))
if __name__=='__main__':main()
