"""Static reducing linker. Preserve plugin callable names. No execution of generated code."""
import ast,re
_CONV='''    values[33]=tuple([(k,tuple([(v,tuple(t))for v,t in a]))for k,a in values[33]])
    for i in (38,39,45):values[i]=tuple([(k,tuple([(tuple(t),v)for t,v in a]))for k,a in values[i]])
    values[40]=tuple([(k,tuple([(tuple(t),tuple(v))for t,v in a]))for k,a in values[40]])
    values[41]=tuple([(k,tuple(t))for k,t in values[41]])
    values[112]=tuple([(tuple(k),s,i)for k,s,i in values[112]])
'''
def once(code,old,new):
    assert code.count(old)==1,old
    return code.replace(old,new)
def constants(p):
    p=once(p,'    def frozen(row):\n        return tuple(map(frozen,row)) if type(row) is list else row\n','')
    return once(p,'    for i in (33, 38, 39, 40, 41, 45, 112):values[i]=frozen(values[i])\n',_CONV)
def split(bridge):
    start=bridge.index('def _xx_factory64(')
    header,impl=bridge[:start],bridge[start:]
    impl=once(impl,'from .product import _rt64_compile,_L64\n','')
    check=ast.parse(impl)
    assert not any(isinstance(x,(ast.Global,ast.Nonlocal)) for x in ast.walk(check))
    names=sorted({x.name for x in check.body if isinstance(x,ast.FunctionDef)}|{x.id for x in ast.walk(check) if isinstance(x,ast.Name)and isinstance(x.ctx,ast.Store)and x.col_offset==0}|{a.asname or a.name for x in check.body if isinstance(x,(ast.Import,ast.ImportFrom))for a in x.names})
    assert set(('_xx_factory64','switch38','drop196','_adjust_factory64'))<=set(names)
    assert '_runtime48'not in bridge
    factory='\n@lru_cache(maxsize=1)\ndef _runtime48():\n from types import SimpleNamespace\n'
    factory+=''.join(' '+line if line.strip()else line for line in impl.splitlines(True))
    factory+=' return SimpleNamespace(**locals())\n'
    body=ast.parse(factory).body[0].body
    assert [ast.dump(x)for x in check.body]==[ast.dump(x) for x in body[1:-1]]
    side=header+'from .product import _runtime48,_rt64_compile,_L64\n_implementation48=_runtime48()\n'
    side+=''.join(n+'=_implementation48.'+n+'\n' for n in names)
    assert not set(names)&{'infer64','infer_channels64'}
    return factory,side
def transform(product:bytes,plugin:bytes)->tuple[bytes,bytes]:
    assert __debug__ and all(v.endswith(b'\n') and b'\r'not in v for v in(product,plugin))
    p=constants(product.decode('utf8'))
    assert '_runtime48'not in p
    factory,side=split(plugin.decode('utf8'))
    def static(m):
        name=m.group(1)
        assert name in ('_xx_factory64','switch38','drop196','_adjust_factory64')
        return name+'=_runtime48().'+name
    p,n=re.subn(r'from \.plugin64 import (\w+)',static,p)
    assert n in (4,5)and 'from .plugin64 import 'not in p
    for text in (p+factory,side):ast.parse(text)
    return (p+factory).encode('utf8'),side.encode('utf8')
