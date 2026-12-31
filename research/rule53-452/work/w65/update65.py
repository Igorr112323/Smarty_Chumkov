"""Explicit additional inference modules from registered families, original engine and matched fold."""
import system65 as sys65
from system65 import *
import ctxload65 as cx
import credload65 as stacked
import lazy2build65 as engine
import ridgeload65 as linear
from lossless import codec65 as codec
from lean3 import stage3v2 as l3
def extended_reader(family):
    if 'ridge/borders65.py' in DEFINITIONS[family]:return linear
    if 'credit/contrast65.py' in DEFINITIONS[family]:return stacked
    raise KeyError('requires corroboration')
def mandatory(family):
    return 'clauses/resolve65b.py' in DEFINITIONS[family]
def early_integrated(files,meta):
    name='spanver/rule53.py'
    assert name not in meta['lazy']['changes'] and b'def _direct(' not in files[name]
    transformed=engine.l1.early_rule(files)
    if mandatory(meta['family']):
        line=b'    if immediate is not None:\n'
        assert transformed.count(line)==1
        branch=(b'        if immediate or answer.strip()!=document.strip():\n'
                b'            from . import resolve65b as verify_scope\n'
                b'            immediate=verify_scope.after_direct(immediate,answer,document)\n')
        transformed=transformed.replace(line,line+branch)
    meta['lazy']['changes'][name]=dict(before=H(files[name]),after=H(transformed))
    files[name]=transformed
    return files,meta
def fast_stage(files,meta):
    assert meta['family'] in DEFINITIONS and meta['route']=='index'
    files,meta=engine.l1.stage(files,meta)
    if meta['index']!=0:files,meta=early_integrated(files,meta)
    files,meta=engine.complete(files,meta,more=())
    return l3.apply(files,meta)
EXT=PACK/'updated'
GP_TAG='a1'
GP_SIG='8e8f327b065fba8ecf9185d53077c51299e883854f2172f6763510d04bbfdf0d'
EXTREG='e21ee1a7f084d12060d01ed307c187694fbaba7f005df31999989eb7534a707c'
IMPLEMENT=Path(__file__).resolve()
def approved():
    assert sha(EXT/'registration.json')==EXTREG and sha(EXT/'plan.md')==read(EXT/'registration.json')['plan']
    assert sha(Path(engine.__file__))=='98cedabc2a7cae9cb3dfafed74f3195e61d2899448ccd58d786cf6088d0871b5' and sha(Path(stacked.__file__))=='76ee76494f0a18e9bfffd175ea6977f5c20fe5480c3b90b9846608cedf3036ce'
    assert sha(U/'lazy2/l2/complete.json')=='bd05a0f1a87756515642f38de53b8e780f926f6b28023680c58f1e0d2d7ada08'
    return dict(optional=l3.registered(),engine=engine.verify(),parent=sha(U/'gpbuild65b.py'),stack=sha(Path(stacked.__file__)))
DEFINITIONS={}
def load_chain(family):
    assert re.fullmatch('[a-z0-9]+',family)
    spec=read(U/family/'entry.json')
    module=spec['module']
    assert re.fullmatch('[a-z0-9_]+',module)
    assert spec['signed']['gfit/'+GP_TAG+'/complete.json']==GP_SIG
    inventory=read(U/family/'portable.json')
    assert sha(U/family/'portable.json')==spec['signed'][family+'/portable.json']
    parts=inventory['modules']
    assert parts[0]=='gview/witness65.py' and parts[-1]==family+'/'+module+'.py'
    assert len(parts)==len(set(parts)) and all(re.fullmatch('[a-z0-9]+/[a-z0-9_]+[.]py',n)for n in parts)
    DEFINITIONS[family]=tuple(parts)
    reader=extended_reader(family)
    if reader is linear:
        assert spec['signed']['ridge/a1/complete.json']==linear.RANK and sha(Path(linear.__file__))==spec['signed']['ridgeload65.py']
    if reader in (stacked,linear):
        assert spec['signed']['credit/a1/complete.json']==stacked.CRE and sha(Path(stacked.__file__))==spec['signed']['credload65.py']
    return reader.context_init(GP_SIG,GP_TAG)
def extension(family):
    checkcache()
    fixed=deps()
    core=load_chain(family)
    assert family in DEFINITIONS and sha(EXT/'registration.json')==EXTREG
    reg=read(EXT/'registration.json')
    assert reg['plan']==sha(EXT/'plan.md')
    for n,h in reg['pins'].items():assert sha(U/n)==h
    series=U/family;d=series/'a1'
    entry=read(series/'entry.json')
    assert entry['id']==family and entry['source']==REF and entry['plan']==PLAN
    assert sha(series/'registration.json')==entry['registered'] and sha(series/'plan.md')==read(series/'registration.json')['plan']
    assert sha(series/'entry.json')==read(d/'start.json')['entry']
    assert entry['module']==Path(DEFINITIONS[family][-1]).stem
    assert set(DEFINITIONS[family])<=set(entry['signed'])
    for sub,h in entry['signed'].items():assert sha(U/sub)==h
    s=read(d/'choice.json')
    assert s['name']==family and s['no_T_used'] and s['source']==REF and s['script']==entry['script']
    assert sha(d/'menu.json')==read(d/'start.json')['menu']
    assert sha(d/'start.json')==s['begin'] and sha(d/'choice.json')==read(d/'complete.json')['selection']
    if mandatory(family):
        assert s['order']==sha(d/'schedule.json')
        schedule=read(d/'schedule.json')
        assert schedule['fixed']==s['fixed'] and schedule['nested']==s['nested']
        assert schedule['lock']==sha(series/'lock.json') and s['lock']==schedule['lock']
        lock=read(series/'lock.json')
        assert lock['core_choice']==sha(U/lock['family']/'a1/choice.json') and lock['core_fixed']==read(U/lock['family']/'a1/choice.json')['fixed']
    else:
        assert s['order']==sha(d/'ranking.json')
        assert read(d/'ranking.json')['ordered'][0]['index']==s['fixed']
    assert s['params']==read(d/'menu.json')['parameters'][s['fixed']]
    return s,dict(approved=approved(),base=fixed,code=sha(IMPLEMENT),registration=EXTREG,family=family,entry=sha(series/'entry.json'),
                   choice=sha(d/'choice.json'),closed=sha(d/'complete.json'),sources=entry['signed'],context=core,fit=GP_SIG)
def install_heads(family,label,obj,r,files,meta):
    programs=cx.context_init(GP_SIG,GP_TAG)
    added={}
    for sub,h in sorted(programs.items()):
        filename='spanver/'+Path(sub).name
        if filename=='spanver/__init__.py':continue
        if filename in ('spanver/module.py','spanver/types.py'):
            assert H(files[filename])==h
            continue
        if filename=='spanver/locate.py':
            assert H(files[filename])==h and (W/sub).read_bytes()==files[filename]
            added[filename]=h
            continue
        assert filename not in files
        data=(W/sub).read_bytes()
        assert H(data)==h
        files[filename]=data
        added[filename]=h
    assert len(added)==16 and 'spanver/locate.py' in added
    reader=extended_reader(family)
    obj=reader.load(label,r,GP_SIG,GP_TAG)
    assert reader in (stacked,linear)
    meta.update(credit_fit=stacked.CRE,credit_weights=sha(stacked.TRAIN/label/'weights.json'),
                credit_active=digest(obj['credit65']),raw_gfit=digest(cx.load(label,r,GP_SIG,GP_TAG)))
    expected=dict(cx.load(label,r,GP_SIG,GP_TAG),credit65=stacked.attachment(label,r))
    if reader is linear:
        meta.update(ridge_fit=linear.RANK,ridge_weights=sha(linear.ROOT65/label/'weights.json'),
                    ridge_active=digest(obj['ridge65']))
        expected.update(ridge65=linear.attachment(label,r))
    assert obj==expected and jbytes(obj)==jbytes(expected)
    data=jbytes(obj)
    weight=codec.encode(data)
    assert codec.decode(weight,H(weight),H(data),len(data))==data
    stage='ridge' if reader is linear else 'credit'
    for ver in ('cp310','cp312'):
        src=read(U/'packing/a1'/(ver+'.json'))
        signed=json.loads(src['output'])
        item,=[q for q in signed['details'] if q['fold']==label and q['model']==stage]
        assert signed['model']=='L65a' and signed['n']==33 and item['raw']==H(data) and item['packed']==H(weight)
        assert item['size']==len(data) and item['bytes']==len(weight)
    resource='spanver/decode65.py'
    assert resource not in files
    decoder=(U/'lossless/decode65.py').read_bytes()
    assert H(decoder)==read(EXT/'registration.json')['pins']['lossless/decode65.py']
    files[resource]=decoder
    meta.update(raw_length=len(data),storage='L65a',decoder=H(decoder),semantic=mandatory(family))
    files['spanver/context65.zlib']=weight
    return dict(meta,heads={},scales=dict(context65=H(weight),decoded=H(data),size=len(data)),programs=added,raw_context=H(data),context_fit=GP_SIG,
                active_weights=sha(cx.GDIR/GP_TAG/label/'active.json'),recipe_context=obj['recipe'])
def make_adapter(family,name,params,heads):
    module=Path(DEFINITIONS[family][-1]).stem
    source='"""Contextual confirmation inside rule53, after the unmodified selector."""\n'
    source+='NAME = '+repr(name)+'\nPARAM = '+repr(tuple(params))+'\n'
    source+='HEADS = '+repr(heads)+'\n'
    source+="""
from functools import lru_cache
@lru_cache(maxsize=1)
def _context():
    import json
    from .decode65 import decode
    from pathlib import Path
    data=Path(__file__).with_name('context65.zlib').read_bytes()
    return json.loads(decode(data,HEADS['context65'],HEADS['decoded'],HEADS['size']))
def transform(spans,answer,document,*,after=None):
    from .evidence34 import _FAST_PARAMS
"""
    source+="    from . import "+module+" as post\n"
    source+="    result=post.restore(spans,answer,document,PARAM,fast=(_FAST_PARAMS,_context))\n"
    source+="    return result if after is None else after(result,answer,document)\n"
    return source.encode()
def assembly(family,idx,label,folds,box,orig):
    s,control=extension(family)
    assert idx==s['fixed'] or (label!='full' and idx==s['nested'][label[:-1]][int(label[-1])])
    files,meta=prepare_system('width',347,label,folds,box,orig,'index')
    assert meta['method']=='rule53-width-347' and meta['scale'] is None
    obj,ref=get_weights(label,folds)
    assert ref['label']==label and all(meta[x]==ref['part'][x] for x in ('D1','gate','fast'))
    assert meta['model']==ref['model']
    name='rule53-'+family+'-'+str(idx)
    params=read(U/family/'a1/menu.json')['parameters'][idx]
    meta.update(method=name,index=idx,settings=params,family=family,history=control['choice'],extension=sha(IMPLEMENT))
    for sub in DEFINITIONS[family]:
        n='spanver/'+Path(sub).name
        assert n not in files
        data=(U/sub).read_bytes()
        assert H(data)==control['sources'][sub]
        files[n]=nonew(data,n)
        meta['source_hashes'][sub]=H(data)
    meta=install_heads(family,label,obj,ref,files,meta)
    if mandatory(family):
        lock=read(U/family/'lock.json')
        meta.update(core=lock['family'],core_fixed=lock['core_fixed'],core_index=params[1],core_choice=lock['core_choice'],schedule=sha(U/family/'a1/schedule.json'))
    files['spanver/rule53.py']=make_adapter(family,name,params,meta['scales'])
    files['README.txt']=files['README.txt'].replace(b'rule53-width-347',name.encode())
    assert name.encode() in files['README.txt']
    return finish(box,files,orig,meta,extra=fast_stage)
def two(folder,family):
    s,control=extension(family)
    orig=clean()
    copies=[]
    for j in (1,2):
        box=folder/('copy-'+str(j));box.mkdir()
        body,checks,info,_=assembly(family,s['fixed'],'full',{},box,orig)
        copies.append((body,checks,info))
    assert copies[0]==copies[1]
    for n in ('approval.json','members.json','receipt.json','spanver-0.2.3+rule53.zip'):
        assert (folder/'copy-1'/n).read_bytes()==(folder/'copy-2'/n).read_bytes()
    assert extension(family)==(s,control)
    info=copies[0][-1]
    print('Equal',info['recipe']['method'],info['zip'],info['bytes'],'pass',info['zip_ok'],'members',info['files'],flush=True)
    return info
def build(family,tag):
    assert re.fullmatch('i[0-9a-z]+',tag)
    s,control=extension(family)
    folder=EXT/tag;folder.mkdir()
    key=once(folder/'start.json',dict(utc=now(),program=sha(IMPLEMENT),definition=control,mode='technical',fixed=s['fixed']))
    info=two(folder,family)
    print('Built',family,tag,once(folder/'complete.json',dict(utc=now(),start=key,receipt=info)),flush=True)
if __name__=='__main__':build(*sys.argv[1:])
