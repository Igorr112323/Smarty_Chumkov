"""Read back both real packages against independently checked engineering artifacts."""
from qpaths64 import *
import release_evidence52 as ev
from release_evidence45 import exe_stage,record
from sealinputs64 import add,recheck
import seal64
SOURCE='e53b9ca796285de35d77c8033d8862aaa5c9dfdc1376ce8d4b25a3762181c8a8'
def primary(p):
    assert sha(D/'release_evidence52.py')=='2ee0bc29c3fce37260fc8dd4350ab1fdd64683f3ac92a625f1bd47bfe5b199b2'
    r=record(p,D/'admit52/validation52.json','2038cd2c32e9aec0bab7a79806f33554026975c5068b2148eef5a785e96d8461')
    assert r['method']=='XGP-196' and r['input']==SOURCE
    for k,v in r['pinned'].items():add(p,BASE/k,v)
    return r
def check(phase,sub,key,zip_hash,folder=None,receipt=None):
    assert phase in ('zip','exe')
    pins={}
    t=primary(pins)
    a=ev.generation('R52')/sub/'build-1/spanver-0.4.1.zip'
    _,cfg,z=envelope(a,zip_hash)
    assert z['name']==t['method']
    w=read(W/'xgp/full.json')['models'][z['name']]
    pr=dict(name=t['method'],role='primary',zip=a.relative_to(BASE).as_posix(),weights=w,active=z['plugin_model'],
        zip_sha256=zip_hash,config=z['model_json'],zip_bytes=z['bytes'],zip_ok=z['bytes']<=600000,envelope=z['model_decoded'])
    spec=dict(generation='R52',zip=sub,zip_summary=key)
    base,summary=ev.zip_stage(pins,pr,spec)
    assert pr['input_sha256']==SOURCE and t['technical']==pr['release_technical']
    if phase=='exe':
        assert folder and receipt
        spec.update(exe=folder,exe_summary=receipt)
        exe_stage(pins,pr,spec,base,summary,ev.BIND)
    add(pins,Path(__file__).resolve())
    recheck(pins)
    print('Verified',phase,len(pins),pr['zip_bytes'],pr.get('exe_bytes'),write_json(
        D/'admit52'/('issued-'+phase+'.json'),dict(inputs=pins,build=pr,spec=spec,preliminary=True)))
if __name__=='__main__':check(*sys.argv[1:])
