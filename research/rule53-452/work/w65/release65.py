"""Release candidate packaging with the signed L4 and per-request evidence context."""
from update65 import *
import update65 as base3
from lean4 import stage4 as l4
from facts.fast import build as fastfact
EXT=PACK/'integrated'
EXTREG='8f2860f27fa6bf3fe1b1c76b413e218513dc9b4440c7104933d2b3aed4e74f75'
IMPLEMENT=Path(__file__).resolve()
def extension(family):
    assert sha(EXT/'registration.json')==EXTREG
    reg=read(EXT/'registration.json')
    assert sha(EXT/'plan.md')==reg['plan']
    for n,h in reg['pins'].items():assert sha(U/n)==h,n
    assert Path(l4.__file__).resolve()==U/'lean4/stage4.py'
    assert Path(fastfact.__file__).resolve()==U/'facts/fast/build.py'
    assert Path(base3.__file__).resolve()==U/'update65.py'
    s,source=base3.extension(family)
    return s,dict(source,base3=source['code'],extended=EXTREG,fastfact=sha(Path(fastfact.__file__)),l4=l4.registered(),code=sha(IMPLEMENT))
def fast_stage(files,meta):
    return l4.apply(*base3.fast_stage(files,meta))
def accelerate(key,data):
    if key=='clauses/resolve65b.py':
        applied=fastfact.patch(data)
        assert H(applied)=='04ca624056144674651169b144b09a24a44d42fb9ff32755c4ad3571f2a5f674'
    else:
        assert key=='clauses/facts65.py'
        applied=fastfact.source(data)
        assert H(applied)=='79a29f74b384a3f4bad59a5dcbe1e8de1b7d9cbc334233369bbcf6c4ae9fd473'
        assert applied==(U/'facts/fast/facts65.py').read_bytes()
    return applied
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
        meta['source_hashes'][sub]=H(data)
        if sub in ('clauses/facts65.py','clauses/resolve65b.py'):
            assert mandatory(family)
            data=accelerate(sub,data)
            meta.setdefault('facts_fast',{})[sub]=H(data)
        files[n]=nonew(data,n)
    meta=install_heads(family,label,obj,ref,files,meta)
    if mandatory(family):
        assert len(meta['facts_fast'])==2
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
