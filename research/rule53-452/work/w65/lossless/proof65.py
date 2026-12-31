"""Sealed profile tests and byte accounting. In-memory resources only."""
import hashlib
import json
import os
import struct
import sys
import zlib

sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from codec65 import PROFILE, encode, decode
from general65 import decode as generic
from study65 import H, js, read, write, d9, examples, context, measure, RAW

CHOICE = '044a5057d0b91a016e674dc71237021ffa3fa5d72f10dd739160991c6cd9aaea'


def rejected(fn,*args):
    try:
        fn(*args)
    except ValueError:
        return 1
    raise AssertionError('Accepted a damaged container')


def reseal(body):
    return hashlib.sha256(body).digest()+body


def damaged(shape, lanes=b'', tail=b'', size=12):
    header=struct.pack('>4s4BII',b'L65a',*PROFILE,size,len(shape))
    return reseal(bytes(32)+header+zlib.compress(shape+lanes,9)+tail)


def adversarial():
    # Use synthetic bytes only. No production data is changed, persisted, or parsed as code.
    tiny=b'[1.5,1.5,2,-4,-0.0,0.0]'
    blob=encode(tiny)
    assert decode(blob)==tiny
    bad=0
    for x in (None,b'',b'X',blob[:80],blob[:-1],blob+b'X',blob[1:],bytearray(blob),
              reseal(blob[32:-1]),reseal(blob[32:]+b'X'),reseal(blob[32:80]+b'\x00'),
              damaged(b'\0'),damaged(b'\1',struct.pack('>I',1<<31)),
              damaged(b'\3',struct.pack('>i',0)),damaged(b'\3',struct.pack('>i',-1)),
              damaged(b'\2',b'\x7f\xf0',bytes(6)),damaged(b'\2',b'\x7f\xf8',bytes(6)),
              damaged(b'\1',b'Q'*8192),damaged(b'0',size=1<<21),damaged(b'123',size=1)):
        bad+=rejected(decode,x)
    for n in (0,31,32,63,64,68,72,76,80,len(blob)-1):
        x=blob[:n]+bytes([blob[n]^128])+blob[n+1:]
        bad+=rejected(decode,x)
        if n>=32:
            bad+=rejected(decode,reseal(x[32:]))
    bad+=rejected(decode,blob,'0'*64)
    bad+=rejected(decode,blob,H(blob),'0'*64)
    bad+=rejected(decode,blob,H(blob),H(tiny),len(tiny)+1)
    for source in (b'',b'[]'*524289,b'{',b'\0',b'\xff'):
        bad+=rejected(encode,source)
    return bad


def verify():
    lock=json.loads(read('final-lock.json'))
    assert lock['choice']==CHOICE
    for name in ('proof65.py','decode65.py','codec65.py'):
        read(name,lock['files'][name])
    choice=json.loads(read('choice.json',CHOICE))
    assert PROFILE==tuple(choice['profile']) and choice['controller']==H(read('controller.json'))
    raw,base,loader=context()
    result=measure(read('decode65.py'),base,loader)
    packed=encode(raw)
    assert packed==encode(raw)
    assert decode(packed,H(packed),RAW,len(raw))==decode(packed)==generic(packed)==raw
    assert js(json.loads(decode(packed)))==raw
    test=hashlib.sha256()
    for source in examples():
        blob=encode(source)
        assert blob==encode(source)
        assert decode(blob)==decode(blob,H(blob),H(source),len(source))==generic(blob)==source
        assert js(json.loads(source))==js(json.loads(decode(blob)))
        test.update(hashlib.sha256(blob).digest())
    synthetic=test.hexdigest()
    selected=choice['python310' if sys.version_info.minor==10 else 'python312']
    assert H(packed)==selected['blob'] and synthetic==selected['synthetic']
    assert len(packed)==selected['length'] and d9(packed)==selected['archive']
    negative=adversarial()
    cost=d9(packed)+result['new_loader_deflate9']
    result.update(length=len(packed),archive=d9(packed),cost=cost,gain=result['old_cost']-cost,
                  if_stored=len(base)-len(packed)+result['old_loader_deflate9']-result['new_loader_deflate9'],
                  conservative=len(base)-max(len(packed),d9(packed))-result['new_loader_deflate9'])
    return dict(status='pass',lock=H(read('final-lock.json')),profile=PROFILE,raw_sha256=H(raw),
                raw_bytes=len(raw),encoded_sha256=H(packed),synthetic_sha256=synthetic,
                synthetic_count=len(examples()),negative=negative,python=sys.version.split()[0],
                zlib=zlib.ZLIB_RUNTIME_VERSION,cost=result,full_package_executed=False)


if __name__=='__main__':
    r=verify()
    write('proof-'+str(sys.version_info.minor)+'.json',r)
    print(js(r).decode())
