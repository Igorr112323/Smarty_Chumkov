"""W66 engineering adapter. Pure transformation of package members, no runtime build step."""
import ast
import json
from pathlib import Path
import struct
import zlib

if __package__:
    from .tables66 import BASE, UNITS, occurrences, sha
else:
    from tables66 import BASE, UNITS, occurrences, sha

HERE=Path(__file__).resolve().parent
TABLES=('8859912d314ef66b554330c8640a57f01f63c7709f0574a97701420f341b69c3',
        '7f2d65e1691499cd23d35822982f7240b031ef159ae74be53bd5ca2a734b9c3e')
CHANGES=(*UNITS,'entry63','integrate65','xx64','xm64','xz64')

def _checked(path, expected):
    raw=path.read_bytes()
    if sha(raw)!=expected:raise ValueError('Invalid build input '+path.name)
    return json.loads(raw)

def _edit(text, before, after):
    if text.count(before)!=1:raise ValueError('Unbound change '+before)
    return text.replace(before,after)

# Keep the original expression text for the normal compiler on untested versions.
# The static SRE integer vectors came from the exact CPython parser and compiler.
# Codes that differ only in the low byte use a spare marker in that byte plane.
def _vectors(rows10,rows12):
    shape=[]
    a,b=bytearray(),bytearray()
    for (meta,x),(other,y) in zip(rows10,rows12,strict=True):
        if meta!=other or len(x)!=len(y):raise ValueError('Unmatched regex structure')
        shape.append((*meta,len(x)))
        fmt='<%dI'%len(x)
        a+=struct.pack(fmt,*x)
        b+=struct.pack(fmt,*y)
    pairs=list(zip(a[::4],b[::4],strict=True))
    if any(a[j::4]!=b[j::4] for j in (1,2,3)):raise ValueError('incompatible high bytes')
    changes=sorted({(x,y) for x,y in pairs if x!=y})
    free=sorted(set(range(256))-{x for x,y in pairs if x==y})
    markers=dict(zip(changes,free[:len(changes)],strict=True))
    table=bytes([len(markers)])+bytes(markers.values())+bytes(x for x,y in changes)+bytes(y for x,y in changes)
    low=bytes(x if x==y else markers[x,y] for x,y in pairs)
    for vals,target in [(bytes(x for x,y in changes),a),(bytes(y for x,y in changes),b)]:
        if low.translate(bytes.maketrans(bytes(markers.values()),vals))!=target[::4]:
            raise ValueError('SRE table failed round trip')
    lanes=table+low+b''.join(a[j::4] for j in (1,2,3))
    return repr(tuple(shape)),repr(zlib.compress(lanes,9).hex())

UNPACK='''
# Generated pairs of SRE tables, with public re.compile as the portable path.
def _abi66():
    import sys
    if sys.implementation.name!='cpython' or sys.byteorder!='little':return 0
    import _sre
    if _sre.CODESIZE!=4:return 0
    return {((3,10,11),20171005):10,((3,12,14),20221023):12}.get((sys.version_info[:3],_sre.MAGIC),0)

def _words66(blob,new):
    import sys,zlib
    blob=zlib.decompress(bytes.fromhex(blob))
    m=blob[0]
    lanes=blob[1+3*m:]
    n=len(lanes)//4
    k=1+2*m if new else 1+m
    data=bytearray(4*n)
    data[::4]=lanes[:n].translate(bytes.maketrans(blob[1:1+m],blob[k:k+m]))
    for i in (1,2,3):
        data[i::4]=lanes[i*n:(i+1)*n]
    if sys.byteorder=='little':
        return memoryview(data).cast('I').tolist()
    import struct
    return list(struct.unpack('<%dI'%n,data))
'''

REGEX='''
def _regex66(patterns,shape,blob):
    abi=_abi66()
    if not abi:return tuple(re.compile(p,f) for p,f in patterns)
    import _sre
    words=_words66(blob,abi==12)
    out=[]
    k=0
    for (p,_),(f,g,n) in zip(patterns,shape,strict=True):
        out.append(_sre.compile(p,f,words[k:k+n],g,{},(None,)*(g+1)))
        k+=n
    return tuple(out)
'''

def _entry(text,shape,packed):
    line=text.splitlines()[3]
    rows=ast.literal_eval(line.split('=',1)[1])
    names=[(flags,v[0]) for flags,v in rows]
    tables=UNPACK+'''
def _tables66(new):
    words=_words66('''+packed+''',new)
    out=[]
    k=0
    for (flags,p),(f,g,n) in zip('''+repr(tuple(names))+','+shape+''',strict=True):
        out.append([flags,[p,f,words[k:k+n],g,{},[None]*(1+g)]])
        k+=n
    return out
CONSTANTS=_tables66(False)
'''
    body='''
def _build():
    abi=_abi66()
    if abi:
        import _sre
        tables=CONSTANTS if abi==10 else _tables66(True)
        def linked(idx,expression,flags=0):
            expected,items=tables[idx]
            if flags!=expected or items[0]!=expression:raise RuntimeError('Ошибка таблицы регулярных выражений.')
            return _sre.compile(*items[:5],tuple(items[-1]))
        return linked
    return lambda idx,expression,flags=0:re.compile(expression,flags)
'''
    text=_edit(text,line,tables).replace('3.10.11 compiler output','3.10.11 and 3.12.14 compiler output')
    return text[:text.index('def _build():')]+body+text[text.index('_bind=_build()'):]

def _module(name,text,shape,packed):
    occurrences_=occurrences(text)
    patterns=tuple((p,f) for _,_,p,f,_ in occurrences_)
    if len(patterns)!=len(ast.literal_eval(shape)):raise ValueError('Unmatched expression count')
    lines=text.encode('utf-8').splitlines(keepends=True)
    offsets=[0]
    for line in lines:offsets.append(offsets[-1]+len(line))
    raw=text.encode('utf-8')
    for i,(node,op,p,f,args) in reversed(list(enumerate(occurrences_))):
        lo=offsets[node.lineno-1]+node.col_offset
        hi=offsets[node.end_lineno-1]+node.end_col_offset
        ref='_rx66[%d]'%i
        if op!='compile':ref+='.'+op+'('+','.join(map(ast.unparse,args))+')'
        raw=raw[:lo]+ref.encode()+raw[hi:]
    txt=raw.decode('utf-8')
    helper=UNPACK+REGEX if name=='evidence34' else 'from .evidence34 import _regex66\n'
    extra=helper+'_rx66=_regex66('+repr(patterns)+','+shape+','+packed+')\n'
    first,rest=txt.split('\n',1)
    # Every target module starts with a one-line docstring. Keep it and import re
    # before asking the local helper to construct any expressions.
    if name=='evidence34':extra='import re\n'+extra
    return first+'\n'+extra+rest

MEMO='''
# Last result per operation inside a single postprocessing call. The guarded
# callers never mutate any of the shared records. Do not use this for public API calls.
from functools import wraps as _wraps66
_math66=ContextVar("spanver.postprocess66",default=None)

def _once66(fn):
    @_wraps66(fn)
    def call(*args,**kw):
        slots=_math66.get()
        if not slots or kw:return fn(*args,**kw)
        old=slots.get(fn)
        if old is not None:
            prev,value=old
            if len(args)==len(prev) and all(x is y for x,y in zip(args,prev)):return value
            if fn.__name__=='_risk_matrix' and len(args)==len(prev)==2 and args[0] is prev[0] and args[1]==prev[1]:
                return value
        value=fn(*args)
        slots[fn]=args,value
        return value
    return call

@contextmanager
def _post66(a,d):
    slots={None:True} if _bound65(a,d) is not None else None
    token=_math66.set(slots)
    try:
        yield
    finally:
        if slots is not None:slots.clear()
        _math66.reset(token)
'''

def _optimize(name,text):
    if name=='evidence34':
        return text+MEMO
    if name=='integrate65':
        line='    return parent.restore(raw,a,d,tuple(param[2:]),fast=fast)'
        return _edit(text,line,'    from .evidence34 import _post66\n    with _post66(a,d):\n    '+line)
    targets={'xx64':['prep64','logits','_risk_matrix'],'xm64':['sample64'],'xz64':['observed']}
    if name in targets:
        first,rest=text.split('\n',1)
        text=first+'\nfrom .evidence34 import _once66\n'+rest
        for fun in targets[name]:
            text=_edit(text,'\ndef '+fun+'(','\n@_once66\ndef '+fun+'(')
    if name=='xx64':
        text=_edit(text,'import math,re\n','import math,re\nfrom operator import mul as _mul66\n')
        text=_edit(text,'math.fsum(x*y for x,y in zip(weights,col))','math.fsum(map(_mul66,weights,col))')
    return text

def apply(files):
    """Accept a mapping of spanver/name.py to bytes. Return a new dict. Caller owns manifest."""
    inventory=_checked(HERE.parent/'origin.json',BASE)['files']
    t,u=(_checked(HERE/('regex'+v+'.json'),h)['rows'] for v,h in zip(('310','312'),TABLES,strict=True))
    out=dict(files)
    for name in CHANGES:
        key='spanver/'+name+'.py'
        if type(files.get(key)) is not bytes or sha(files[key])!=inventory[key]:
            raise ValueError('Unsupported source '+key)
        text=files[key].decode('utf-8')
        if name in t:
            shape,packed=_vectors(t[name],u[name])
            text=_entry(text,shape,packed) if name=='entry63' else _module(name,text,shape,packed)
        text=_optimize(name,text)
        ast.parse(text)
        out[key]=text.encode('utf-8')
    return out