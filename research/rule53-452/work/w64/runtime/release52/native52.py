"""Authenticated local PYZ/CArchive comparison. Never calls a code object from a PyInstaller archive."""
from pathlib import Path
from types import CodeType
import io,marshal,sys,ast,json,zlib,importlib.util
ROOT=Path(__file__).resolve().parent
HOME=ROOT.parent
sys.path[:0]=[str(ROOT),str(HOME)]
import pe64 as old,win52 as exe
from bundle64 import sha,shafile,read,receipt,CP310
from codec64 import exact_json
PLAN='ca33920f67fd94237cafca210313fcf795febd461896e399ecbd3f7c20a3e762'
EDITS=HOME.parent/'edits/adjust.py'
EDITS41=HOME.parent/'edits41/adjust.py'
F29='91f351b39d54bec021bf5778f09f353e7b286d099f48d39a767776ae1f66ea8c'
F41='d1913ae9688bd6f5f4821f284d190b312e282e9bac7aa7f269235d79969c62b8'
FORMS={'XGP-196':('L48','spanver.product','_xx_factory64'),'XGO-5':('L46','spanver.product','_xx_factory64')}
SWITCH={'L48':[],'L46':['switch38']}
NATIVE='3b91cce93d020c5c55510dede62d5f9f12448db7563493bb1ad6b9bd78b180c2'
WORD_SHA='48085ee3665df8ed3194e5f08f783056acef9d96dc749767bdee38ec36a6847d'
TABLE_SHA='b8d84e781112ef7b5ec61633f349e5f7ae4ab89c483029e2a294aca986f9ab33'
LITERAL_SHA='cd754ec21798267a855e3d0afbcee4f8a3de9e95b436e3e7885a458d9ad054a0'
def _codec():
    file=HOME/'light33/patterns.py'
    assert shafile(file)=='171666ed86c389ea658be1c360a32a172fe09a79cb2c8cc3bd8bb56ad182afcd'
    spec=importlib.util.spec_from_file_location('paired33_codec',file)
    module=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    module.HERE=ROOT
    return module
def _template(codec):
    raw=read(HOME/'light33/template/runtime64.z')
    assert sha(raw)==codec.ORIGINAL=='45de0ff7243e566fe37888d50ed930e71d3a5843125eb9f33007ef45d8c0eec3'
    assert shafile(EDITS)==F29
    return raw
def asset_details(raw,meta):
    """Trusted paired33 payload. Require all 86 exact native CPython programs on both ABIs."""
    require()
    sealed=meta['asset']
    assert sha(raw)==NATIVE==sealed['payload'] and sealed['format']=='paired33'
    codec=_codec()
    base=_template(codec)
    known,report=codec.resource(base)
    mode=meta['link']['mode']
    registered=meta[mode.lower()]
    assert registered['native']==meta['l43']['native']==meta['l41']['native']==meta['l38']['native']
    assert registered['mode']==mode and registered['native']==meta[registered['source_mode'].lower()]['native']
    assert report==registered['native'] and registered['table']==NATIVE
    assert registered['table_bytes']==sealed['bytes']==len(raw)
    assert zlib.decompress(raw)==zlib.decompress(known)
    values,keys,aliases,words=codec.split(raw)
    old_values,old_keys,old_aliases,old_words=codec.fields(zlib.decompress(base))
    assert len(old_keys)==75 and len(old_words)==43826*4 and len(old_values)==144
    assert keys[:75]==old_keys and aliases==old_aliases and words.startswith(old_words) and values[:144]==old_values
    assert sha(words)==WORD_SHA==sealed['word_sha']
    assert sha(exact_json(keys))==TABLE_SHA==sealed['table']
    assert sha(exact_json(values))==LITERAL_SHA==sealed['literal_sha']
    assert len(keys)==86==sealed['keys'] and len(values)==155==sealed['unique']
    assert len(aliases)==43 and aliases==sealed['bound']
    assert [report['compilers'][v]['abi'] for v in ('3.10.11','3.12.14')]==sealed['signatures']
    assert len(words)==53902*4==sealed['words']*4
    return dict(patterns=86,aliases=43,unsigned_words=53902,sha256=NATIVE,old_words=43826,
         checked_compilers=report['compilers'],format='paired33',source_programs=75,added_expressions=11,
         source_asset=sha(base),expanded_same=True)
def check_edits(body,files):
    codec=_codec()
    expected=read(EDITS)
    assert sha(expected)==F29 and sha(files['spanver/runtime64.z'])==NATIVE
    values,keys,bind,body0=codec.fields(zlib.decompress(_template(codec)))
    ids,slots,mapped=codec.originals(values,keys)
    expression=codec.convert_f29(expected.decode(),mapped)
    updated=read(EDITS41)
    assert sha(updated)==F41
    before,after=expected.decode(),updated.decode()
    prefix='def adjust64('
    branch='def _many('
    assert before.count(prefix)==after.count(prefix)==after.count(branch)==1 and branch not in before
    assert before[:before.index(prefix)]==after[:after.index(branch)]
    previous=expression
    expression=previous[:previous.index(prefix)]+after[after.index(branch):]
    assert before[:before.index(prefix)]+expression[expression.index(branch):]==after
    assert expression[:expression.index(branch)]+before[before.index(prefix):]==previous
    assert ast.dump(body)==ast.dump(ast.parse(expression))
    # The code points at physical patterns with the exact original strings and flags.
    rows,actual,_,_=codec.split(files['spanver/runtime64.z'])
    assert rows==values and [(rows[k[0]],k[1])for k in actual]==ids
    assert [k[0]for k in actual]==slots
    assert len(ids)==86 and sum(map(len,mapped.values()))==11
    return dict(source=F41,predecessor=F29,legacy_conversion=sha(previous.encode('utf8')),converted=sha(expression.encode('utf8')),slots=mapped,identical_recovery=True)
def require():
    assert shafile(ROOT/'plan.md')==PLAN and shafile(EDITS)==F29 and shafile(EDITS41)==F41
    exe.require()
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
            mandatory=k in required,f41=('_adjust_factory64' in functions and '_many' in functions and 'adjust64' in functions),
            detector=(factory in functions if factory else False))
        assert entries[k]['f41']==(k==owner)
        owner_factory='spanver.product' if mode=='L48' else 'spanver.plugin64'
        assert entries[k]['detector']==(bool(factory) and k==owner_factory)
        if k=='spanver.product':
            imports=sorted(n.names[0].name for n in ast.walk(bodies[k]) if isinstance(n,ast.ImportFrom)
                           and n.level==1 and n.module=='plugin64')
    pipeline={'switch38','active38','features38','correction38','_xx_factory64'}
    product=bodies['spanver.product']
    side=bodies['spanver.plugin64']
    if mode=='L48':
        assert imports==[] and sha(files['spanver/plugin64.py'])==exe.PLUGIN
        assert not any(isinstance(node,ast.ImportFrom) and node.level and
                       (node.module=='plugin64' or any(k.name=='plugin64' for k in node.names))
                       for node in ast.walk(product))
        holders=[n for n in product.body if isinstance(n,ast.FunctionDef)and n.name=='_runtime48']
        assert len(holders)==1
        local={f.name for f in holders[0].body if isinstance(f,ast.FunctionDef)}
        pipeline|={'drop196','score196','signals196','margin196','features196','below196','_adjust_factory64'}
        assert pipeline<=local
        calls=[k.attr for k in ast.walk(product)if isinstance(k,ast.Attribute)and isinstance(k.value,ast.Call)
               and isinstance(k.value.func,ast.Name)and k.value.func.id=='_runtime48']
        assert sorted(calls)==sorted(['_adjust_factory64','switch38','switch38','drop196','_xx_factory64'])
        aliases={n.value.attr for n in side.body if isinstance(n,ast.Assign)and isinstance(n.value,ast.Attribute)
               and isinstance(n.value.value,ast.Name)and n.value.value.id=='_implementation48' and len(n.targets)==1
               and isinstance(n.targets[0],ast.Name)and n.targets[0].id==n.value.attr}
        assert pipeline<=aliases
        public={n.name for n in side.body if isinstance(n,ast.FunctionDef)}
        assert public=={'infer64','infer_channels64'}
        assert sha(files['spanver/entry63.py'])==exe.ENTRY63
        assert sha(files['spanver/ranker_weights_v26.zlib'])==exe.SV26
        assert sha(files['spanver/tree_model.py'])==exe.DECODER
    else:
        assert mode=='L46' and imports==sorted(['_xx_factory64',*SWITCH[mode]])
        assert pipeline<=set(names(source_code(files['spanver/plugin64.py'],'spanver/plugin64.py')))
    placed,=[node for node in ast.walk(bodies[owner]) if isinstance(node,ast.FunctionDef) and node.name=='_adjust_factory64']
    assert isinstance(placed.body[-1],ast.Return) and placed.body[-1].value.id=='adjust64'
    body=ast.Module(body=placed.body[:-1],type_ignores=[])
    proof=check_edits(body,files)
    assets={k:sha(v) for k,v in files.items() if k.startswith('spanver/') and not k.endswith(('.py','.pyc'))}
    for name in ('model64.json.z','runtime64.z','ranker_weights_v26.zlib','model_head.json','share_calibration.json'):
        assert 'spanver/'+name in assets
    model=zlib.decompress(files['spanver/model64.json.z'])
    doc=json.loads(model)
    assert doc['name'] in ('TECH-'+method,method)
    return dict(mode=mode,source_only=True,mandatory=required,entries=entries,imports=imports,assets=assets,
          model_json=sha(model),name=doc['name'],edits_owner=owner,edits_sha=F41,legacy_sha=F29,paired_edits=proof,executable_built=False)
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
    assert {'spanver.plugin64','spanver.entry63','spanver.product','spanver.tree_model'}<=set(stat['core'])
    assert set(check['mandatory'])=={'spanver.plugin64','spanver.product'}
    assert all(stat['core'][n]['sha256']==sha(files[n.replace('.','/')+'.py']) for n in ('spanver.tree_model','spanver.entry63'))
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
