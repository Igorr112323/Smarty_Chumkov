"""Explicit additional inference modules from registered families, original engine and matched fold."""
import system65 as sys65
from system65 import *
EXT=PACK/'extended'
EXTREG='9e44d11c775f5bef238df897bbf06ef53013a6477dba4479cf394f0cccd9e79b'
IMPLEMENT=Path(__file__).resolve()
DEFINITIONS={
 'style':('style/style65.py',),
 'focus':('style/style65.py','afit/answer65.py','focus/focus65.py')}
def extension(family):
    checkcache()
    fixed=deps()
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
    assert s['order']==sha(d/'ranking.json') and sha(d/'menu.json')==read(d/'start.json')['menu']
    assert sha(d/'start.json')==s['begin'] and sha(d/'choice.json')==read(d/'complete.json')['selection']
    assert read(d/'ranking.json')['ordered'][0]['index']==s['fixed']
    assert s['params']==read(d/'menu.json')['parameters'][s['fixed']]
    return s,dict(base=fixed,code=sha(IMPLEMENT),registration=EXTREG,family=family,entry=sha(series/'entry.json'),
                   choice=sha(d/'choice.json'),closed=sha(d/'complete.json'),sources=entry['signed'])
def install_heads(family,label,obj,r,files,meta):
    style=obj['base']['style']
    assert digest(style)==r['part']['style']
    data=zlib.compress(jbytes(style),9)
    files['spanver/style65.zlib']=data
    heads=dict(style65=H(data))
    keys=dict(style=r['part']['style'])
    if 'afit/answer65.py' in DEFINITIONS[family]:
        from length65 import answer_weight
        _=answer_weight(label,r)
        z=(U/'afit/a1'/label/'weights.z').read_bytes()
        assert H(z)==read(U/'afit/a1'/label/'complete.json')['weights']
        files['spanver/answer65.zlib']=z
        heads['answer65']=H(z)
        keys['answer']=r['part']['answer']
    return dict(meta,scales=heads,heads=keys)
def make_adapter(family,name,params,heads):
    module=Path(DEFINITIONS[family][-1]).stem
    text='"""Integrated document checker, inclusive Unicode intervals."""\n'
    text+='NAME = '+repr(name)+'\nPARAM = '+repr(tuple(params))+'\n'
    text+='HEADS = '+repr(heads)+'\n'
    text+="""
from functools import lru_cache
@lru_cache(maxsize=1)
def _fitted():
    from pathlib import Path
    import hashlib,zlib,json
    from .evidence34 import _FAST_PARAMS
    def load(stem):
        binary=Path(__file__).with_name(stem+'.zlib').read_bytes()
        if hashlib.sha256(binary).hexdigest()!=HEADS[stem]:raise ValueError('Unexpected parameters')
        return zlib.decompress(binary)
    fitted=(_FAST_PARAMS,json.loads(load('style65')))
"""
    if 'answer65' in heads:
        text+="    from . import answer65\n    fitted+=(answer65.load(load('answer65')),)\n"
    text+="    return fitted\ndef transform(spans,answer,document,*,after=None):\n"
    text+="    from . import "+module+" as sweep\n"
    text+="    result=sweep.restore(spans,answer,document,PARAM,fast=_fitted())\n"
    text+="    return result if after is None else after(result,answer,document)\n"
    return text.encode('utf8')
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
    files['spanver/rule53.py']=make_adapter(family,name,params,meta['scales'])
    files['README.txt']=files['README.txt'].replace(b'rule53-width-347',name.encode())
    assert name.encode() in files['README.txt']
    return finish(box,files,orig,meta,extra=request_scoped)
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
