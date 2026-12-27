"""Extension of the same verified packaging method to later preregistered stages."""
from ship63 import *
from cross63 import stage_job
from importlib import import_module
from continuity63 import source
EXTRA=RUN/'ship-final'
CROSS=RUN/'cross-final'

def addon(stage):
    assert stage.isascii() and stage.isalpha() and len(stage)<=3
    module=import_module('export'+stage+'63')
    assert module.STAGE==stage
    return module

def extra_code(stage):
    p=addon(stage)
    files=deployable('G')
    for name in p.MODULES:
        path=name+'63.py'
        files['spanver/'+path]=standard((CODE/path).read_text('utf8')).encode()
    s=files['spanver/entry63.py'].decode().replace('_decode_G','_decode_'+stage)
    a=s.index('def _decode_'+stage+'(');b=s.index('def _feed(',a)
    s=s[:a]+standard(p.BODY)+'\n'+s[b:]
    assert s.count('base.channels(')==2 and stage=='S'
    s=standard('import memory63 as layers\n')+s.replace('base.channels(','layers.channels(').replace('conditional-copy-lm-v1','layered-copy-lm-v1')
    files['spanver/entry63.py']=s.encode()
    return files

def assemble_ext(stage,fast=True):
    assert plan('compile')==COMPILATION
    allmods=extra_code(stage)
    order=ORDER+tuple(x for x in addon(stage).MODULES if x not in ORDER)
    main=allmods.pop('spanver/entry63.py')
    allmods.pop('spanver/product.py')
    extra={}
    patterns=[] if fast else None
    source=[LOADER if fast else 'from types import SimpleNamespace as _Namespace\n']
    dep={k[8:-5] for k in allmods}
    if 'facts' in dep:dep.add('russian')
    assert not dep-set(order)
    for name in order:
        if name not in dep:continue
        if name=='russian':body=baseline_files()['spanver/russian_stem.py']
        else:body=allmods['spanver/'+name+'63.py']
        node=ast.parse(body)
        exports=['stem'] if name=='ground' else ['NUMBER_WORDS_DIGITS'] if name=='facts' else []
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

@lru_cache(None)
def kernel(stage,fast):
    code=assemble_ext(stage,fast)
    return code,genpyc(code) if fast else {}
def resource(item,key):
    stage=item['stage']
    model=addon(stage).parameters(item,key)
    assert model['theta'][:10]==weights('A',key)['theta']
    cfg=dict(name=item['name'],stage=stage,recipe=item['recipe'],weights=model,schema=FROZEN)
    blob=encode(cfg)
    assert jbytes(cfg)==jbytes(decode(blob))
    return cfg,blob
def make(item,key):
    return release(item,key,kernel,resource)
def main(stage):
    p=addon(stage)
    start=read(RUN/stage/'start.json')
    assert start['plan']==plan(stage)
    assert all(sha(CODE/n)==v for n,v in start['files'].items())
    assert read(RUN/stage/'full.json')['repeat']
    files={n:sha(CODE/n) for n in SOURCES+('projector63.py','cross63.py','deep63.py','export'+stage+'63.py')}
    lock(EXTRA/stage/'start.json',dict(utc=now(),kernel=files,plan=plan('package'),frozen=sha(RUN/stage/'lock.json'),
                                      full=sha(RUN/stage/'full.json')))
    if not (EXTRA/stage/'index.json').is_file():one_stage(stage,EXTRA,make,kernel.cache_clear)
    g,_,_,splits,_,_=source()
    stage_job(stage,g,splits,EXTRA,CROSS,resource)
if __name__=='__main__':main(sys.argv[1])
