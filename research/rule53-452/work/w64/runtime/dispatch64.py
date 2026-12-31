"""Optional static CPython regex dispatch and explicit, precomputed token channels for 0.4.1."""
from pathlib import Path
import ast,json,subprocess,re,sys,hashlib,textwrap
HOME=Path(__file__).resolve().parent
sys.path.insert(0,str(HOME))
import link64,pack64
from budget64 import local_env
PLAN='62c949e69015dea178e3029aa3ceac5f8e515db5dd165f269ffc501a94b28d49'
MODES=('X0','X1','X2','X3')
def signature(data):
    a=list(data)
    a[1]=tuple(a[1])
    return tuple(a)
def patterns(history):
    """Collect ordinary string literals and statically bound generator constants."""
    result=set()
    class Scan(ast.NodeVisitor):
        def __init__(self):self.mapping={}
        def visit_GeneratorExp(self,node):
            if len(node.generators)==1 and isinstance(node.generators[0].target,ast.Name):
                binding=node.generators[0]
                if isinstance(binding.iter,(ast.Tuple,ast.List)):
                    try:values=ast.literal_eval(binding.iter)
                    except (ValueError,TypeError):values=()
                    if values and all(isinstance(x,str) for x in values):
                        key=binding.target.id
                        old=self.mapping
                        self.mapping=dict(old,**{key:tuple(values)})
                        self.visit(node.elt)
                        self.mapping=old
                        return
            self.generic_visit(node)
        def visit_Call(self,node):
            if is_re(node) and 1<=len(node.args)<=2 and not node.keywords:
                first=node.args[0]
                if isinstance(first,ast.Constant) and type(first.value) is str:strings=[first.value]
                elif isinstance(first,ast.Name):strings=self.mapping.get(first.id,())
                else:strings=()
                flags=0
                if len(node.args)==2:
                    v=node.args[1]
                    if (not isinstance(v,ast.Attribute) or not isinstance(v.value,ast.Name) or
                        v.value.id!='re' or v.attr not in ('I','U','UNICODE','IGNORECASE','M','S','A','ASCII','X')):
                        strings=()
                    else:flags=int(getattr(re,v.attr))
                for s in strings:result.add((s,flags))
            self.generic_visit(node)
    for tree,_,_ in history.values():Scan().visit(tree)
    return sorted(result)

def is_re(call):
    func=call.func
    return (isinstance(func,ast.Attribute) and func.attr=='compile' and isinstance(func.value,ast.Name) and func.value.id=='re')
class Redirect(ast.NodeTransformer):
    def visit_Call(self,node):
        if is_re(node):node.func=ast.Name(id='_rt64_compile',ctx=ast.Load())
        return self.generic_visit(node)

def tables(values):
    payload=pack64.json_bytes(values)
    rows=[]
    for version,py in pack64.CPYTHONS.items():
        command=[str(py),'-B','-I','-S','-X','utf8',str(HOME/'sre64.py'),version]
        trial=subprocess.run(command,input=payload,capture_output=True,env=local_env(),cwd=HOME,timeout=60)
        if trial.returncode:raise RuntimeError(trial.stderr.decode('utf8','replace')[-1300:])
        result=json.loads(trial.stdout)
        sig=signature(result['abi'])
        assert '.'.join(map(str,sig[1]))==version
        assert len(result['tables'])==len(values)
        table=[]
        for (pat,f),(expected,params) in zip(values,result['tables'],strict=True):
            exp,actual,code,groups,lookup,index=params
            assert pat==exp and f==expected and all(type(x) is int for x in code)
            table.append((exp,expected,actual,tuple(code),groups,tuple(sorted(lookup.items())),tuple(index)))
        rows.append((sig,tuple(table)))
    return rows

SRE_HEAD=r'''def _rt64_regex(signature=None):
    import sys,unicodedata
    if sys.implementation.name!='cpython':
        return re.compile
    try:
        import _sre
        actual=(sys.implementation.name,sys.version_info[:3],sys.implementation.cache_tag,
                sys.platform,sys.byteorder,sys.maxsize.bit_length(),unicodedata.unidata_version,_sre.MAGIC,_sre.CODESIZE)
    except (ImportError,AttributeError):
        return re.compile
    if signature is not None and signature!=actual:
        return re.compile
'''
SRE_TAIL=r'''    else:
        return re.compile
    index={(row[0],row[1]):row[2:] for row in table}
    def compile_checked(pattern,flags=0):
        if type(pattern) is not str or not isinstance(flags,int):
            return re.compile(pattern,flags)
        entry=index.get((pattern,int(flags)))
        if entry is None:return re.compile(pattern,flags)
        final_flags,code,groups,names,lookup=entry
        return _sre.compile(pattern,final_flags,list(code),groups,dict(names),lookup)
    return compile_checked
_rt64_compile=_rt64_regex()
'''
def regex_program(history):
    values=patterns(history)
    if not values:raise link64.Unsupported('No statically declared regular expressions')
    source=SRE_HEAD
    stamps={}
    for j,(sig,table) in enumerate(tables(values)):
        source+=('    if ' if j==0 else '    elif ')+'actual=='+repr(sig)+':\n'
        source+='        table='+repr(table)+'\n'
        stamps['.'.join(map(str,sig[1]))]=dict(signature=sig,rows=len(table),table_sha256=pack64.sha(pack64.json_bytes(table)))
    source+=SRE_TAIL
    for tree,_,_ in history.values():Redirect().visit(tree)
    return source,dict(static_expressions=len(values),patterns_sha256=pack64.sha(pack64.json_bytes(values)),
                       signatures=stamps,bytes=len(source.encode('utf8')))

HANDOVER=r'''def _checked_rows64(a,vectors):
    for match,values in zip(_TOK.finditer(a),vectors,strict=True):
        if len(values)!=5 or not all(math.isfinite(x) for x in values):
            raise ValueError('Требуется 5 конечных признаков на токен.')
        yield match.start(),match.end()-1,values,token_risk(values)

'''
DISPATCH=r'''    if hasattr(plugin64,'infer_channels64'):
        if tuple(cfg['model'].get('theta',()))!=tuple(cfg['theta']):
            raise ValueError('Параметры модели и параметров текущего обучения не совпадают.')
        intervals,events,vectors=plugin64.infer_channels64(d,a,cfg['model'])
        source=_checked_rows64(a,vectors)
    else:
        if hasattr(plugin64,'analyze64'):
            intervals,events=plugin64.analyze64(d,a,cfg['model'])
        else:
            intervals=plugin64.infer64(d,a,cfg['model'])
            events=()
        source=token_rows64(a,d)
'''
def reuse(source):
    lower=source.index("    if hasattr(plugin64,'analyze64'):")
    upper=source.index('    intervals=tuple(intervals)',lower)
    source=source[:lower]+DISPATCH+source[upper:]
    token='    for l,r,t,v in token_rows64(a,d):'
    assert source.count(token)==1
    return source.replace(token,'    for l,r,t,v in source:')+'\n'+HANDOVER

def generate(product,sources,mode):
    if pack64.shafile(HOME/'plan-technical.md')!=PLAN:raise ValueError('Technical registration changed')
    if mode not in MODES:raise ValueError(mode)
    opt=MODES.index(mode)
    source=link64.common(product)
    detail=dict(mode=mode,source_sha=pack64.sha(product),plan=PLAN,
        program=pack64.shafile(HOME/'dispatch64.py'),compiler=pack64.shafile(HOME/'sre64.py'))
    if opt:
        history=link64.records(sources)
        extra=''
        if opt>=2:extra,detail['regex']=regex_program(history)
        if opt>=3:source=reuse(source)
        source=link64.union(source,history,extra)
        detail['order']=list(history)
        detail['deps']={k:v[1] for k,v in history.items()}
    compile(source,'spanver/product.py','exec',dont_inherit=True,optimize=0)
    return source.encode('utf8'),detail

def make_zip(plugin,model,theta,name,root=pack64.SOURCE,demo=False,mode='X3'):
    def adapter(product,sources,layout):
        assert (layout=='P0')==(mode=='X0')
        return generate(product,sources,mode)
    return pack64.make_zip(plugin,model,theta,name,root,demo,'P0' if mode=='X0' else 'P1',adapter)
