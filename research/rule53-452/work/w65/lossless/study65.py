"""Open one authorized resource and compare fixed reversible formats. Never import the model."""
import hashlib
import json
import os
import struct
import sys
import zlib

HERE = os.path.dirname(os.path.abspath(__file__))
if __name__=='__main__':
    sys.path.insert(0,HERE)
from write65 import pieces,lanes,assemble,pack
from general65 import decode

BASE = 'F:/Smarty_Chumkov_work/work/w65/'
PKG = BASE+'package/portable/i7/copy-1/'
MODEL = 'spanver/context65.zlib'
PROGRAM = 'gpfast65.py'
REGISTRATION = 'd3671af57710d1aecef0425f0d3afc87bbc1d696c11d43dc07d08f1923f3d847'
ZIP = 'd103327006b6aac02c3b46a9162d9ebaa4be250c7f6d732f5c1877cd5250c4e8'
RAW = 'bebada0e5895505956277dd2559656a728cdd6a1f4912ea8e89a51a928f43a38'
LOADER = b"""from functools import lru_cache
@lru_cache(maxsize=1)
def _context():
    import json
    from pathlib import Path
    data=Path(__file__).with_name('context65.zlib').read_bytes()
    return json.loads(decode(data,HEADS['context65']))
"""

def H(b):
    return hashlib.sha256(b).hexdigest()


def js(obj):
    return json.dumps(obj,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False).encode()


def read(path,signature=None):
    with open(path,'rb') as f:
        data = f.read()
    if signature is not None and H(data)!=signature:
        raise ValueError('Pin mismatch')
    return data


def context():
    assert __debug__ and sys.flags.no_site and sys.flags.isolated and sys.flags.dont_write_bytecode
    assert sys.flags.utf8_mode and sys.version.split()[0] in ('3.10.11','3.12.14')
    assert os.path.normcase(os.getcwd())==os.path.normcase(HERE)
    assert os.path.normcase(HERE)==os.path.normcase(BASE+'lossless')
    assert os.environ['TEMP'].lower()==HERE.lower()
    reg=json.loads(read('registration.json',REGISTRATION))
    read('plan.md',reg['plan'])
    lock=json.loads(read('controller.json'))
    assert lock['registration']==REGISTRATION
    for name in ('write65.py','general65.py','study65.py','select65.py'):
        read(name,lock['files'][name])
    got={k:read(PKG+k,reg['files'][k]) for k in ('receipt.json','approval.json','members.json','expanded/'+MODEL)}
    rec,approval,members=(json.loads(got[k+'.json']) for k in ('receipt','approval','members'))
    old=got['expanded/'+MODEL]
    assert rec['zip']==approval['zip']==ZIP and rec['bytes']==583374
    assert rec['members']==H(got['members.json']) and rec['approved']==H(got['approval.json'])
    assert H(old)==members[MODEL]==approval['files'][MODEL] and len(old)==73327
    raw=zlib.decompress(old)
    assert H(raw)==rec['recipe']['raw_context']==RAW and len(raw)==194123 and raw==js(json.loads(raw))
    src=read(BASE+PROGRAM,reg['loader']).replace(b'\r\n',b'\n')
    lower=src.index(b'from functools import lru_cache\n@lru_cache')
    old_loader=src[lower:src.index(b'def transform(spans,answer,document,*,after=None):',lower)]
    assert b'json.loads(zlib.decompress(data))' in old_loader
    return raw,old,old_loader


def examples():
    v=[0.0,-0.0,1e300,5e-324,-1.7976931348623157e308,1.7976931348623157e308]
    ints=[-(1<<30),(1<<30)-1,-(1<<30)-1,1<<30,0,-1,2**85]
    random_bits=[]
    for i in range(97):
        x=struct.unpack('>d',hashlib.sha256(str(i).encode()).digest()[:8])[0]
        if x-x==0:
            random_bits.append(x)
    return (
        b'0',b'null',b'{}',b'[]',b'true',b'"45e-03"',b'-0.0',
        js([ints,ints[::-1],v,v[::-1],v,[],{},True,None,False]),
        js({'слово №1.23':['"17.9"','\\123', '12e+4','💠\n\t\u0001\u0002\u0003',{'1.2e3':-0.0}]}),
        b'\t{\n "z" : [ -0, -0.00, 1e+7, 0.00e-1, 1.00, 5E20, 4.0 ],"k":true }\r\n',
        js([random_bits,random_bits[2::3],random_bits[::-1],ints*8]),
        js([{'x':i, 'd':i/17, 't':[i/17,-(i%19),0.002]} for i in range(101)]))


def d9(data):
    z=zlib.compressobj(9,zlib.DEFLATED,-15,8,zlib.Z_DEFAULT_STRATEGY)
    return len(z.compress(data)+z.flush())


def measure(source,base,original):
    new_loader = source.rstrip()+b'\n'+LOADER
    result=dict(resource=len(base),resource_deflate9=d9(base),decoder=len(source),
                decoder_deflate9=d9(source),old_loader_deflate9=d9(original),new_loader_deflate9=d9(new_loader))
    result['old_cost']=result['resource_deflate9']+result['old_loader_deflate9']
    return result


def compare():
    raw,base,load = context()
    spec=measure(read('general65.py'),base,load)
    fixtures=(raw,*examples())
    prepared=tuple(map(pieces,fixtures))
    versions=[sys.version.split()[0],zlib.ZLIB_RUNTIME_VERSION]
    trials=[]
    for i in range(6):
        for r in range(4):
            all_parts=[lanes(p,i,r) for p in prepared]
            for high,compression in ((1,1),(1,2),(2,1),(2,2),(8,1),(8,2),(8,0)):
                mode=(i,r,high,compression)
                sample_hash=hashlib.sha256()
                for j,(source,arrays) in enumerate(zip(fixtures,all_parts,strict=True)):
                    blob=assemble(source,arrays,mode)
                    assert blob==assemble(source,arrays,mode)
                    restored=decode(blob,H(blob),H(source),len(source))
                    assert source==restored
                    if j:
                        sample_hash.update(hashlib.sha256(blob).digest())
                    else:
                        packed=blob
                outer=d9(packed)
                cost=outer+spec['new_loader_deflate9']
                trials.append(dict(profile=mode,length=len(packed),archive=outer,cost=cost,
                                   gain=spec['old_cost']-cost,blob=H(packed),synthetic=sample_hash.hexdigest()))
    assert len(trials)==168
    return dict(versions=versions,spec=spec,registration=REGISTRATION,controller=H(read('controller.json')),
                raw=RAW,synthetic=len(fixtures)-1,trials=trials)


def write(name,obj):
    data=js(obj)+b'\n'
    with open(name,'xb') as f:
        assert f.write(data)==len(data)
    assert read(name)==data
    print(name,H(data))


if __name__=='__main__':
    result=compare()
    write('costs-'+str(sys.version_info.minor)+'.json',result)
