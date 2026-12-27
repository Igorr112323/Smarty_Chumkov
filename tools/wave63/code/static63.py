"""Link only statically selected project sources. Recompile their expression literals once."""
from compiler63 import *
from bundle63 import fast_product
import subprocess
from bytecheck63 import genpyc

COMPILATION='a5951caed6b2a2e2c7607012955b4ad1ed1b8f73a60a1de6b9de684aca59fe5a'
ORDER=('ground','monotone','density','lean','witness','style','locate','russian','facts','resolve','residual','chain','local','trace','budget')
LOADER="""import re,sys
from types import SimpleNamespace as _Namespace
def _build():
    if sys.implementation.name=='cpython' and sys.version_info[:3]==(3,10,11):
        import _sre
        if _sre.MAGIC==MAGIC and _sre.CODESIZE==WIDTH:
            def linked(idx,expression,flags=0):
                expected,items=CONSTANTS[idx]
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


from bundle63 import fast_product
from compiler63 import spec,book
CPP='static63.py'

def slim_product(stamp):
    text=fast_product().decode()
    files=baseline_files()
    sh=files['spanver/share_calibration.py'].decode()
    risk=files['spanver/answer_risk.py'].decode()
    chunks=[]
    for f in ast.parse(sh).body:
        if isinstance(f,ast.FunctionDef) and f.name in ('copy_novelty','predict','estimate'):
            chunks.append(ast.get_source_segment(sh,f))
    proc='\n'.join(chunks)
    proc=proc.replace('def estimate(answer, document):','def estimate(answer, document, payload):')
    proc=proc.replace("    payload = json.loads(FILE.read_text(encoding='utf-8')) if FILE.is_file() else {}","")
    proc=proc.replace('FILE.', '_CFILE.')
    assert "def estimate(answer, document, payload)" in proc
    text=text.replace('from .answer_risk import attach',risk)
    text=text.replace('from . import share_calibration as _share',"_CFILE=Path(__file__).with_name('share_calibration.json')")
    text=text.replace('from .release63 import MODEL_SHA, CALIBRATION_SHA, NAME',stamp.decode())
    text=text.replace('    _verified(_share.FILE,CALIBRATION_SHA)',"    calibration=json.loads(_verified(_CFILE,CALIBRATION_SHA))")
    text=text.replace('    return cfg\n',"    cfg['_mixture']=calibration\n    return cfg\n")
    text=text.replace('_share.FILE','_CFILE').replace('_share.copy_novelty','copy_novelty')
    text=text.replace('_share.estimate(answer,document)',"estimate(answer,document,model['_mixture'])")
    assert '_share.' not in text
    return (text+'\n'+proc+'\n').encode()

def add_M(item,key):
    import fitM63 as m
    obj=m.load(key)
    idx=m.rt.pos(*item['recipe'][:4])
    return dict(schema=FROZEN,name=item['name'],stage='M',recipe=item['recipe'],
            weights={'theta':obj['theta'],'limits':{idx:obj['limits'][idx]}})

def code_block(stage):
    op=task(stage)
    if stage=='M':
        base=deployable('G')
        base['spanver/budget63.py']=standard((CODE/'budget63.py').read_text('utf8')).encode()
        base['spanver/residual63.py']=standard((CODE/'residual63.py').read_text('utf8')).encode()
        s=base['spanver/entry63.py'].decode().replace('_decode_G','_decode_M')
        s=s.replace("if stage in ('G','H','J','K'):","if stage in ('G','H','J','K','M'):")
        a=s.index('def _decode_M(');b=s.index('def evidence(',a)
        s=s[:a]+"""def _decode_M(a,b,w,z,e,model,r):
    from . import budget63 as bd
    values,ch=bd.features(a,b,w,e,model['theta'])
    return bd.decide(values,model['limits'],r,z),ch

"""+s[b:]
        s=s.replace('    ptr=0','    ptr=0\n    nt=sum(1 for _ in base._TOK.finditer(a))')
        s=s.replace('decode(a,b,w,z,local,model,r)','decode(a,b,w,nt,local,model,r)')
        base['spanver/entry63.py']=s.encode()
    else:base=deployable(stage)
    return base

def assembly(stage,fast=True):
    assert plan('compile')==COMPILATION
    allmods=code_block(stage)
    main=allmods.pop('spanver/entry63.py')
    allmods.pop('spanver/product.py')
    extra={}
    patterns=[] if fast else None
    source=[LOADER if fast else 'from types import SimpleNamespace as _Namespace\n']
    dep={k[8:-5] for k in allmods}
    if 'facts' in dep:dep.add('russian')
    assert not dep-set(ORDER)
    for name in ORDER:
        if name not in dep:continue
        if name=='russian':body=baseline_files()['spanver/russian_stem.py']
        else:body=allmods['spanver/'+name+'63.py']
        node=ast.parse(body)
        exports=['stem'] if name=='ground' else []
        if name=='lean':
            node.body=[x for x in node.body if not ((isinstance(x,ast.FunctionDef) and x.name=='run') or (isinstance(x,ast.ImportFrom) and x.module=='spanver.share_calibration'))]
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
    main=main.decode().replace("        from array import array\n        left=array('I');right=array('I');rt=array('d')","""        if len(a)>131072:
            from array import array
            left=array('I');right=array('I');rt=array('d')
        else:left=[];right=[];rt=[]""")
    last=Lower(patterns).visit(ast.parse(main))
    source.append(ast.unparse(ast.fix_missing_locations(last)))
    if fast:source.insert(0,compiler(patterns).decode())
    extra['spanver/entry63.py']=('\n'.join(source)+'\n').encode()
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

def select_config(item,key):
    return add_M(item,key) if item['stage']=='M' else configuration(item,key)
def pack_dev(stage,fast=True):
    item=spec(stage,book(stage)['chosen']['S'])
    cfg=select_config(item,'full')
    st=encode(cfg)
    code=dict(baseline_files())
    stamp=("MODEL_SHA="+repr(rawhash(st))+"\nCALIBRATION_SHA="+repr(rawhash(code['spanver/share_calibration.json']))+
           "\nNAME="+repr(item['name'])+"\n").encode()
    src,pyc=compiled(stage,fast)
    code.update(src)
    code.update(pyc)
    code['spanver/compact63.dat']=st
    code['spanver/product.py']=slim_product(stamp)
    prod=genpyc({'spanver/product.py':code['spanver/product.py']})
    assert pyc==genpyc(src)
    code.update(prod)
    code['spanver/__init__.py']=('__version__ = "'+VERSION+'"\n').encode()
    code['README.txt']=documentation(item,[])
    archive=signed(code)
    return archive,dict(item,bytes=len(archive),sha256=rawhash(archive),fast=fast)

