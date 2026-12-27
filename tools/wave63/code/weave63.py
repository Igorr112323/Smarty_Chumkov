"""Link only statically selected project sources. Recompile their expression literals once."""
from compiler63 import *
from bundle63 import fast_product
import subprocess
from bytecheck63 import genpyc

COMPILATION='a5951caed6b2a2e2c7607012955b4ad1ed1b8f73a60a1de6b9de684aca59fe5a'
ORDER=('ground','monotone','density','lean','witness','style','locate','russian','facts','resolve','residual','chain','local','trace')
LOADER="""import re,sys
from types import SimpleNamespace as _Namespace
def _build():
    if sys.implementation.name=='cpython' and sys.version_info[:3]==(3,10,11):
        import _sre
        from . import patterns63 as saved
        if _sre.MAGIC==saved.MAGIC and _sre.CODESIZE==saved.WIDTH:
            def linked(idx,expression,flags=0):
                expected,items=saved.CONSTANTS[idx]
                if flags!=expected or items[0]!=expression:raise RuntimeError('Ошибка таблицы регулярных выражений.')
                return _sre.compile(*items[:5],tuple(items[-1]))
            return linked
    return lambda idx,expression,flags=0:re.compile(expression,flags)
_bind=_build()
"""

class Lower(ast.NodeTransformer):
    def __init__(self,patterns):self.patterns=patterns
    def visit_ImportFrom(self,node):
        if node.module=='spanver.russian_stem':
            return ast.parse('russian_stem=_lib_russian.russian_stem').body[0]
        if node.level==1 and not node.module and len(node.names)==1 and node.names[0].name.endswith('63'):
            alias=node.names[0]
            return ast.parse((alias.asname or alias.name)+'=_lib_'+alias.name[:-2]).body[0]
        return node
    def visit_Call(self,node):
        if isinstance(node.func,ast.Attribute) and isinstance(node.func.value,ast.Name) and node.func.value.id=='re':
            if node.func.attr=='compile' and self.patterns is not None:
                assert 1<=len(node.args)<=2 and not node.keywords
                text=ast.literal_eval(node.args[0])
                assert isinstance(text,str)
                flags=0
                if len(node.args)>1:
                    fl=node.args[1]
                    assert isinstance(fl,ast.Attribute) and fl.value.id=='re' and fl.attr in ('I','U','UNICODE','M','S')
                    flags=int(getattr(re,fl.attr))
                key=(text,flags)
                if key not in self.patterns:self.patterns.append(key)
                node.func=ast.Name('_bind',ast.Load())
                node.args.insert(0,ast.Constant(self.patterns.index(key)))
        return self.generic_visit(node)

def compiler(patterns):
    command=[os.environ['PY10'],'-I','-B','-S','-X','utf8',str(CODE/'patternbuild63.py')]
    p=subprocess.run(command,input=jbytes(patterns),capture_output=True,env=env_clean(),timeout=30)
    if p.returncode:raise ValueError(p.stderr.decode('utf8',errors='replace')[-800:])
    output=json.loads(p.stdout)
    assert output['version']=='3.10.11' and len(output['groups'])==len(patterns)
    for (pat,flags),(prev,body) in zip(patterns,output['groups'],strict=True):
        assert flags==prev and pat==body[0]
    # Constant tuples let the interpreter load whole tables without constructing Python lists at import.
    # No conversion of instruction sequences except serializing them as exact ordered int lists.
    return ('"""Static CPython 3.10.11 compiler output. Generated. Do not edit."""\n'
            'MAGIC='+repr(output['magic'])+'\nWIDTH='+repr(output['codesize'])+
            '\nCONSTANTS='+repr(output['groups'])+'\n').encode()

def assembly(stage,fast=True):
    assert plan('compile')==COMPILATION
    allmods=deployable(stage)
    main=allmods.pop('spanver/entry63.py')
    allmods.pop('spanver/product.py')
    extra={}
    patterns=[] if fast else None
    source=[LOADER if fast else 'from types import SimpleNamespace as _Namespace\n']
    dep=set(modules(stage))
    if 'facts' in dep:dep.add('russian')
    assert not dep-set(ORDER)
    for name in ORDER:
        if name not in dep:continue
        if name=='russian':body=baseline_files()['spanver/russian_stem.py']
        else:body=allmods['spanver/'+name+'63.py']
        node=ast.parse(body)
        exports=[]
        for stmt in node.body:
            if isinstance(stmt,(ast.FunctionDef,ast.ClassDef)):exports.append(stmt.name)
            if isinstance(stmt,ast.Assign):
                for key in stmt.targets:
                    assert isinstance(key,ast.Name)
                    exports.append(key.id)
            assert not any(isinstance(z,(ast.Global,ast.Nonlocal)) for z in ast.walk(stmt))
        node=Lower(patterns).visit(node)
        inner=ast.unparse(ast.fix_missing_locations(node))
        prefix='_assemble_'+name
        source.append('def '+prefix+'():\n'+'\n'.join('    '+s for s in inner.splitlines())+
            '\n    return _Namespace('+','.join(x+'='+x for x in exports)+')\n_lib_'+name+'='+prefix+'()\n')
    last=Lower(patterns).visit(ast.parse(main))
    source.append(ast.unparse(ast.fix_missing_locations(last)))
    if fast:extra['spanver/patterns63.py']=compiler(patterns)
    extra['spanver/entry63.py']=('\n'.join(source)+'\n').encode()
    extra['spanver/product.py']=fast_product()
    for k,v in extra.items():compile(v,k,'exec')
    return extra
def signed(code):
    code.pop('SHA256SUMS.txt',None)
    code['SHA256SUMS.txt']=manifest(code)
    return zipped(code)
@lru_cache(64)
def compiled(stage,fast=True):
    defs=assembly(stage,fast)
    byte=genpyc(defs)
    return defs,byte

