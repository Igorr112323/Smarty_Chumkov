"""Static linking for ordinary Python modules and request-local numerical features.
Only explicit relative imports are rewritten. Source files remain in the delivery.
"""
import ast
import hashlib
import sys
import textwrap
import re

PLAN='bbe625cb1c57774e620c8b7e271b293c575949b5434951d7535562458584a2cb'
REQUEST=r'''from contextvars import ContextVar as _ContextVar64
_request64=_ContextVar64('current-token-calculation',default=None)

def token_rows64(answer,document,theta=None):
    """Return immutable (inclusive start, inclusive end, five features, risk) rows.
    Inside the compact plugin this uses exactly the active training fold. Outside the
    plugin an explicit theta is required for isolated training and validation.
    """
    current=_request64.get()
    if current:
        if theta is not None and tuple(theta)!=current[2]:
            raise ValueError('Подмена параметров активного запроса запрещена.')
        if answer==current[0] and document==current[1]:
            if current[3] is None:
                current[3]=tuple(_stream(answer,document,current[2]))
            return current[3]
        theta=current[2]
    validate(answer,document)
    if theta is None:
        theta=_resources()['theta']
    else:
        theta=tuple(theta)
        if len(theta)!=10 or any(type(v) not in (int,float) or not math.isfinite(v) for v in theta):
            raise ValueError('Неизвестный формат параметров пяти каналов.')
    return tuple(_stream(answer,document,theta))

def iter_tokens(answer,document):
    if _request64.get():
        source=token_rows64(answer,document)
    else:
        validate(answer,document)
        source=_stream(answer,document,_resources()['theta'])
    return (dict(start=l,end=r,features=v,risk=x) for l,r,v,x in source)

def _short(a,d,cfg):
    current=[a,d,tuple(cfg['theta']),None]
    reset=_request64.set(current)
    try:
        return _run_plugin64(a,d,cfg)
    finally:
        _request64.reset(reset)
        current.clear()

'''
def common(product):
    source=product.decode('utf8')
    assert source.count('def iter_tokens(')==source.count('def _short(')==1
    source=source.replace('def _short(a,d,cfg):','def _run_plugin64(a,d,cfg):')
    before=source.index('def iter_tokens(')
    after=source.index('def _bounds(',before)
    source=source[:before]+REQUEST+source[after:]
    old="for l,r,t,v in _stream(a,d,cfg['theta']):"
    assert source.count(old)==1
    source=source.replace(old,"for l,r,t,v in token_rows64(a,d):")
    return source

class Unsupported(ValueError):
    """Require original modules if static scope isolation is not demonstrable."""

FORBIDDEN={'__file__','__name__','__cached__','__spec__','__package__','__loader__',
           '__import__','__builtins__','eval','exec','globals','locals','compile'}
NO_IMPORT={'importlib','types','pickle','shelve','marshal','contextvars','subprocess','multiprocessing',
    'os','sys','socket','urllib','http','ctypes','builtins','inspect','dataclasses','pathlib','runpy'}
PUBLIC={'iter_tokens','token_rows64','token_risk','NAMES'}
class Links(ast.NodeTransformer):
    def __init__(self,known):
        self.known=known
        self.deps=[]
        self.annotations=False
    def dependency(self,name):
        if name not in self.known:
            raise Unsupported('Missing explicit dependency '+name)
        if name not in self.deps:self.deps.append(name)
        return "_rt64_modules["+repr(name)+"]"
    def simple(self,mod):
        name=mod.split('.',1)[0]
        if name not in sys.stdlib_module_names or name in NO_IMPORT:
            raise Unsupported('Unsupported external dependency for static assembly: '+name)
    def visit_Import(self,node):
        for alias in node.names:self.simple(alias.name)
        return node
    def visit_ImportFrom(self,node):
        if any(a.name=='*' for a in node.names):raise Unsupported('Wildcard import')
        if node.level==0:
            if node.module=='__future__':
                if len(node.names)==1 and node.names[0].name=='annotations':
                    self.annotations=True
                    return []
                raise Unsupported('Unsupported future flags')
            self.simple(node.module)
            return node
        if node.level!=1:raise Unsupported('Import outside spanver')
        if node.module in ('module','types','russian_stem'):
            return node
        assignments=[]
        for alias in node.names:
            if node.module=='product':
                if alias.name not in PUBLIC:raise Unsupported('Unsupported product import: '+alias.name)
                ref='_rt64_public.'+alias.name
            elif node.module is None and alias.name=='product':
                ref='_rt64_public'
            elif node.module is None:
                ref=self.dependency(alias.name)
            else:
                ref=self.dependency(node.module)+'.'+alias.name
            assignments.append(ast.parse((alias.asname or alias.name)+'='+ref).body[0])
        return assignments

def parse_module(src,known):
    module=ast.parse(src)
    for node in ast.walk(module):
        if isinstance(node,(ast.Global,ast.Nonlocal,ast.AsyncFunctionDef,ast.AsyncWith,ast.AsyncFor)):
            raise Unsupported('Dynamic or async module state')
        if isinstance(node,ast.Name) and node.id in FORBIDDEN:
            raise Unsupported('Dynamic module lookup '+node.id)
        if isinstance(node,ast.Attribute) and node.attr in ('__dict__','__globals__','__code__'):
            raise Unsupported('Introspective operation')
        if isinstance(node,ast.Name) and node.id.startswith('_rt64_'):
            raise Unsupported('Reserved static prefix')
        if isinstance(node,(ast.FunctionDef,ast.ClassDef)) and node.name.startswith('_rt64_'):
            raise Unsupported('Reserved static prefix')
    links=Links(known)
    rewritten=links.visit(module)
    ast.fix_missing_locations(rewritten)
    return rewritten,links.deps,links.annotations

def records(sources):
    modules={}
    for path,content in sorted(sources.items()):
        match=re.fullmatch(r'spanver/([A-Za-z_][A-Za-z0-9_]*)\.py',path)
        if not match:raise Unsupported('Modules must be flat Python files')
        modules[match.group(1)]=content
    if 'plugin64' not in modules:raise Unsupported('Missing plugin64')
    history={}
    visiting=set()
    def add(key):
        if key in history:return
        if key in visiting:raise Unsupported('Cyclic module dependency: '+key)
        visiting.add(key)
        tree,deps,annotations=parse_module(modules[key],modules)
        for dep in deps:add(dep)
        history[key]=(tree,deps,annotations)
        visiting.remove(key)
    add('plugin64')
    if set(history)!=set(modules):raise Unsupported('Unused input modules: '+repr(sorted(set(modules)-set(history))))
    if len({d[2] for d in history.values()})>1:raise Unsupported('Mixed future annotation modes')
    return history

def assemble(history):
    lines=['@lru_cache(maxsize=1)','def _linked_plugin64():',
           '    from types import SimpleNamespace as _rt64_NS',
           '    _rt64_public=_rt64_NS(iter_tokens=iter_tokens,token_rows64=token_rows64,token_risk=token_risk,NAMES=NAMES)',
           '    _rt64_modules={}']
    for j,(key,(tree,deps,annotations)) in enumerate(history.items()):
        worker='_rt64_factory_'+str(j)
        body=ast.unparse(tree)
        lines.extend(['    def '+worker+'():',textwrap.indent(body,'        '),
            "        return _rt64_NS(**{k:v for k,v in locals().items() if not k.startswith('_rt64_')})",
            '    _rt64_modules['+repr(key)+']='+worker+'()'])
    lines+=["    return _rt64_modules['plugin64']",'']
    return '\n'.join(lines)

def union(base,history,extra=''):
    source=base
    mark='    from . import plugin64'
    if source.count(mark)!=1:raise ValueError('Missing unique plugin call')
    source=source.replace(mark,'    plugin64=_linked_plugin64()')
    if history['plugin64'][2]:
        end=source.index('\n')
        source=source[:end]+'\nfrom __future__ import annotations'+source[end:]
    source+='\n'+extra+'\n'+assemble(history)
    return source

def generate(product,sources,mode='P1'):
    source=common(product)
    detail={'mode':mode,'source_sha':hashlib.sha256(product).hexdigest()}
    if mode=='P1':
        history=records(sources)
        source=union(source,history)
        detail['order']=list(history)
        detail['deps']={k:v[1] for k,v in history.items()}
    elif mode!='P0':
        raise ValueError('Expected P0 or P1')
    compile(source,'spanver/product.py','exec',dont_inherit=True,optimize=0)
    return source.encode('utf8'),detail
