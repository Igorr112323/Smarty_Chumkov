"""Authenticated local PYZ/CArchive comparison. Never calls a code object from a PyInstaller archive."""
from pathlib import Path
from types import CodeType
import io,marshal,sys,ast,json,zlib
ROOT=Path(__file__).resolve().parent
HOME=ROOT.parent
sys.path[:0]=[str(ROOT),str(HOME)]
import pe64 as old,compactexe64 as exe
from bundle64 import sha,shafile,read,receipt,CP310
PLAN='e77502968e4315604165311c330916525c3ebee75ce1e43a17495d37778073e6'
EDITS=HOME.parent/'edits/adjust.py'
F29='91f351b39d54bec021bf5778f09f353e7b286d099f48d39a767776ae1f66ea8c'
FORMS={'XU-4843':('L29','spanver.plugin64','_xu_factory64'),
       'XM-3127':('L30','spanver.product',None),
       'XX-1208':('L31','spanver.product','_xx_factory64')}
def require():
    assert shafile(ROOT/'plan.md')==PLAN and shafile(EDITS)==F29
    return old.require()
def normalized(x):
    if type(x) is CodeType:
        return ('code',x.co_name,x.co_argcount,x.co_posonlyargcount,x.co_kwonlyargcount,x.co_nlocals,
                x.co_stacksize,x.co_flags,x.co_code,x.co_names,x.co_varnames,x.co_freevars,x.co_cellvars,
                x.co_firstlineno,x.co_linetable,normalized(x.co_consts))
    if type(x) is tuple:return ('tuple',tuple(normalized(v) for v in x))
    if type(x) is frozenset:return ('frozenset',tuple(sorted((normalized(v) for v in x),key=repr)))
    if type(x) is float:return ('float',x.hex())
    if type(x) is complex:return ('complex',x.real.hex(),x.imag.hex())
    if x is Ellipsis:return ('ellipsis',)
    assert x is None or type(x) in (int,bool,str,bytes)
    return type(x).__name__,x
def names(x):
    entries=[x.co_name]
    for y in x.co_consts:
        if type(y) is CodeType:entries.extend(names(y))
    return entries
def fingerprint(co):
    return sha(repr(normalized(co)).encode('utf8'))
def equivalent(co,other):
    return normalized(co)==normalized(other)
def source_code(source,path):
    return compile(source,path,'exec',dont_inherit=True,optimize=0)
def same(data,source,path):
    """Only use on bytes from the allowlisted T3 or the same process' dual native build."""
    stream=io.BytesIO(data)
    co=marshal.load(stream)
    assert type(co) is CodeType and not stream.read(1)
    fresh=source_code(source,path)
    if not equivalent(co,fresh):raise ValueError('PYZ data does not correspond to '+path)
    return dict(source=sha(source),compiled=sha(data),normalized=fingerprint(co),objects=len(names(co)))
def predicted(files,method):
    require()
    mode,owner,factory=FORMS[method]
    required=['spanver.product']
    if factory:required.append('spanver.plugin64')
    bodies={}
    entries={}
    imports=[]
    for k in ('spanver.product','spanver.plugin64'):
        path=k.replace('.','/')+'.py'
        data=files[path]
        code=source_code(data,path)
        bodies[k]=ast.parse(data)
        functions=names(code)
        entries[k]=dict(sha256=sha(data),normalized=fingerprint(code),objects=len(functions),
            mandatory=k in required,f29=('_adjust_factory64' in functions and 'adjust64' in functions),
            detector=(factory in functions if factory else False))
        assert entries[k]['f29']==(k==owner)
        assert entries[k]['detector']==(bool(factory) and k=='spanver.plugin64')
        if k=='spanver.product':
            imports=sorted(n.names[0].name for n in ast.walk(bodies[k]) if isinstance(n,ast.ImportFrom)
                           and n.level==1 and n.module=='plugin64')
    assert imports==({'L29':['_adjust_factory64','_xu_factory64'],'L31':['_xx_factory64'],'L30':[]}[mode])
    placed,=[node for node in ast.walk(bodies[owner]) if isinstance(node,ast.FunctionDef) and node.name=='_adjust_factory64']
    assert isinstance(placed.body[-1],ast.Return) and placed.body[-1].value.id=='adjust64'
    body=ast.Module(body=placed.body[:-1],type_ignores=[])
    assert ast.dump(body)==ast.dump(ast.parse(read(EDITS)))
    assets={k:sha(v) for k,v in files.items() if k.startswith('spanver/') and not k.endswith(('.py','.pyc'))}
    for name in ('model64.json.z','runtime64.z','ranker_weights_v26.zlib','model_head.json','share_calibration.json'):
        assert 'spanver/'+name in assets
    model=zlib.decompress(files['spanver/model64.json.z'])
    doc=json.loads(model)
    assert doc['name'] in ('TECH-'+method,method)
    return dict(mode=mode,source_only=True,mandatory=required,entries=entries,imports=imports,assets=assets,
          model_json=sha(model),name=doc['name'],edits_owner=owner,edits_sha=F29,executable_built=False)
def verified_code(exe_path,expected,files,stat):
    """After the checked archive inventory and a second digest check, compare code without execution."""
    reader=require()
    assert shafile(exe_path)==expected==stat['exe']
    p=reader(str(exe_path))
    codes={}
    assert shafile(exe.ENTRY)==exe.ENTRY_HASH
    main=same(p.extract('exe_entry'),read(exe.ENTRY),'exe_entry.py')
    for name,entry in p.toc.items():
        if entry[4]!='z':continue
        embedded=p.open_embedded_archive(name)
        for unit in sorted(embedded.toc):
            if unit not in stat['core']:continue
            path=stat['core'][unit]['source']
            compiled=embedded.extract(unit,raw=True)
            assert sha(compiled)==stat['core'][unit]['compiled'] and unit not in codes
            codes[unit]=same(compiled,files[path],path)
    assert set(codes)==set(stat['core']) and shafile(exe_path)==expected
    return dict(entry=main,modules=codes,matched=len(codes),executed=False)
def inventory(path,expected,files,method):
    path=path.resolve(strict=True)
    assert ROOT in path.parents and path.parent.name=='dist' and path.parent.parent.name in ('build-1','build-2')
    stat=old.inventory(path,expected,files)
    check=predicted(files,method)
    actual=verified_code(path,expected,files,stat)
    assert check['name']==method and check['assets']==stat['resources']
    for k in check['mandatory']:
        assert check['entries'][k]['normalized']==actual['modules'][k]['normalized']
    assert check['edits_owner'] in stat['core']
    stat.update(schema='archive-reader.2',comparison=actual,required=check,source_identity=True)
    return stat
def rehearsal():
    """Reinspect only the pinned 0.4.1 demonstration T3 prior to a release."""
    require()
    stat=old.rehearsal()
    digest=sha(receipt(stat))
    assert digest=='dfed6a3130b9aa20e190053f40cab6b37d1531d834a4b5448fe60b81d6a4fa3b'
    files={x['source']:read(old.T3_AREA/'src'/x['source']) for x in stat['core'].values()}
    actual=verified_code(old.T3_AREA/'dist/spanver.exe',old.T3,files,stat)
    assert actual['matched']==53
    return dict(schema='rehearsal.2',archive=digest,exe=old.T3,bytes=stat['bytes'],
                headroom=exe.CAP-stat['bytes'],counts=stat['counts'],comparison=actual,executed=False)
if __name__=='__main__':
    from budget128 import task_limits
    usage=task_limits()
    result=rehearsal()
    print(result['exe'],result['headroom'],result['comparison']['matched'],sha(receipt(result)),usage())
