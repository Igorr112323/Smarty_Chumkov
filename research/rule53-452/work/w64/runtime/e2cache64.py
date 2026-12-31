"""Lossless numeric caches for the original E2 regular expressions. The E2 predictor remains byte-identical."""
from pathlib import Path
import struct,ast,json,sys,zlib
HOME=Path(__file__).resolve().parent
sys.path.insert(0,str(HOME))
import dispatch64
from bundle64 import sha,shafile,wrapper,json_bytes
from functools import lru_cache
PLAN='7952c3706cc98e9ea917d2a439ca4ae1013d4d129567d8cd702ff4b93de63d15'
MARK=b'def _assemble_ground():'
INTRO='''"""E2. Exact generated regex tables with an ordinary re.compile fallback."""
import re,sys
from types import SimpleNamespace as _Namespace
def _build(signature=None):
    plain=lambda idx,expression,flags=0:re.compile(expression,flags)
    if sys.implementation.name!='cpython':return plain
    try:
        import _sre,unicodedata,zlib
        actual=(sys.implementation.name,sys.version_info[:3],sys.implementation.cache_tag,
                sys.platform,sys.byteorder,sys.maxsize.bit_length(),unicodedata.unidata_version,_sre.MAGIC,_sre.CODESIZE)
    except (ImportError,AttributeError):
        return plain
    if signature is not None and signature!=actual:return plain
'''
TAIL='''    else:return plain
    words=memoryview(zlib.decompress(payload)).cast('I')
    def linked(idx,expression,flags=0):
        pattern,expected,final,groups,lookup,names,first,last=records[idx]
        if expression!=pattern or flags!=expected:raise RuntimeError('Ошибка таблицы регулярных выражений.')
        return _sre.compile(pattern,final,list(words[first:last]),groups,dict(lookup),names)
    return linked
_bind=_build()

'''
def original(source):
    if sha(source)!=wrapper.E2_SOURCE or source.count(MARK)!=1:
        raise ValueError('Unexpected E2 source')
    prefix=source[:source.index(MARK)]
    table=ast.literal_eval(next(n.value for n in ast.parse(prefix).body if isinstance(n,ast.Assign)
        and any(isinstance(t,ast.Name) and t.id=='CONSTANTS' for t in n.targets)))
    assert table and all(type(row[0]) is int and type(row[1][0]) is str for row in table)
    return table,source[source.index(MARK):]

@lru_cache(maxsize=2)
def generate(source):
    assert shafile(HOME/'plan-speed.md')==PLAN
    original_table,body=original(source)
    patterns=[(row[1][0],row[0]) for row in original_table]
    versions=dispatch64.tables(patterns)
    program=INTRO
    details={}
    for number,(sig,table) in enumerate(versions):
        version='.'.join(map(str,sig[1]))
        assert sig[4]=='little' and sig[-1]==4
        packed=bytearray()
        metadata=[]
        for j,(pattern,expected,final,code,groups,lookup,names) in enumerate(table):
            if version=='3.10.11':
                assert original_table[j]==[expected,[pattern,final,list(code),groups,dict(lookup),list(names)]]
            start=len(packed)//4
            packed.extend(struct.pack('<%dI'%len(code),*code))
            metadata.append((pattern,expected,final,groups,lookup,names,start,len(packed)//4))
        payload=zlib.compress(packed,9)
        assert zlib.decompress(payload)==packed
        program+=('    if ' if number==0 else '    elif ')+'actual=='+repr(sig)+':\n'
        program+='        records='+repr(tuple(metadata))+'\n'
        program+='        payload='+repr(payload)+'\n'
        details[version]=dict(signature=sig,expression_count=len(metadata),table_sha=sha(json_bytes(table)),
                raw_sha=sha(bytes(packed)),packed_sha=sha(payload),raw_bytes=len(packed),packed_bytes=len(payload))
    generated=(program+TAIL).encode('utf8')+body
    assert generated[generated.index(MARK):]==body
    compile(generated,'spanver/entry63.py','exec',dont_inherit=True,optimize=0)
    return generated,dict(original=sha(source),body=sha(body),new=sha(generated),versions=details,
                      patterns_sha=sha(json_bytes(patterns)),compiler=shafile(HOME/'e2cache64.py'))

ADAPTER='''"""Exact XS-0 output with a single computation of the available conditional channels."""
from . import xs64
from . import sem64
from . import entry63 as _q
from .xs64 import infer64
from .product import token_rows64

def _ordinary(doc,answer,theta):
    return tuple(row[2] for row in token_rows64(answer,doc,theta))

def infer_channels64(doc,answer,model):
    theta=model['theta']
    if len(answer)>4096 or len(doc)>65536 or tuple(model['recipe'])!=(1,0,0.,0.,None,-1):
        return infer64(doc,answer,model),(),_ordinary(doc,answer,theta)
    raw,op,semantic=xs64.prepare64(doc,answer,True)
    if raw is None:
        q=xs64._reference(doc,answer,theta)
        return xs64._apply(q,op),(),_ordinary(doc,answer,theta)
    b,rows,links,events=raw
    if op[0]=='clear':
        return (),(),_q._lib_ground.channels(b['lm'],theta)
    x,channels=_q._lib_reach.inputs(answer,b,rows,events,theta)
    q=tuple(tuple(p) for p in _q._lib_reach.decide(x,xs64.Q_RECIPE))
    return xs64._apply(q,op),(),channels
'''
