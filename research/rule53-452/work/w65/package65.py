"""Materialize a clean, self-contained 0.2.3 + rule53 package for one fixed choice and fit."""
from assess65 import *
import ast,importlib,struct,math
from replay65 import fitting,verify_start,prior as pathrun,LANE
from portable import extract65b as carrier
from portable_perf import perf65
from train65 import parts
BASE=U/'portable/base02/copy-1/spanver-0.2.3+rule53.zip'
BASHA='ce8f49fbac53deb014b01cfa1e20877f6cd415cc890d494ea9267d47d0458a5b'
REPLAY='e485732bd1be8190361c183917e3cfd73ede43442b75647338633f86d2569dfe'
REF='d3474aef8d435c93a0b0e723c27b2a38b0c5073808bbe970d478ddd9fd892ad7'
REGP='0236fed162803bc98ed080489bc19f7a348d22d611bfae0ed3005cb6225608f6'
PACK=U/'package'
THIS=Path(__file__).resolve()
FAMILIES={'support':'a1','bridge':'a2','duo':'a1','width':'a1','cue':'a1'}
COMPONENTS={'support':['fix/logic65.py','support/tight65.py'],'bridge':['bridge/frame65.py','bridge/gate65b.py'],
            'duo':['duo/dual65.py'],'width':['width/widen65.py'],'cue':['cuefit/cues65.py','cue/calibrate65.py']}
ENDPOINT={'support':'tight65','bridge':'gate65b','duo':'dual65','width':'widen65','cue':'calibrate65'}
def H(b):return hashlib.sha256(b).hexdigest()
def nonew(source,name):
    # Keep only the package branches and inference code, preserving original source text.
    text=source.decode('utf8')
    tree=ast.parse(text)
    parts=[]
    for x in tree.body:
        if isinstance(x,ast.If) and ast.unparse(x.test).startswith('__package__ and'):
            parts.extend(ast.get_source_segment(text,sub) for sub in x.body)
        elif isinstance(x,ast.FunctionDef) and x.name in ('menu','grid'):continue
        else:parts.append(ast.get_source_segment(text,x))
    out='\n'.join(parts)+'\n'
    ast.parse(out,feature_version=(3,10))
    assert not any(b in out for b in ('import numpy','from bridge ','from tools ','from width ','from cuefit ','from support ','from fix ','import sklearn'))
    return out.encode()
def deps():
    assert sha(BASE)==BASHA and sha(PACK/'registration.json')==REGP
    assert sha(PACK/'plan.md')==read(PACK/'registration.json')['plan']
    assert sha(LANE/'complete.json')==REF
    verify_start(REPLAY)
    fixed={U/'portable_perf/perf65.py':'5dd7dbc1981a9f57a29f85bd864e79208bf16a7651c80792dcd3a66222f8c1ba',
       U/'portable_features/feat65.py':'6871cc61839818c499795aee3972aa69b3a875c14e63f48868a7db642b966604',
       U/'portable/extract65b.py':'1375cafba7372001bb59ecb6b3329e5dbf244ff0c442b3b87c3e1a9c9a6f79f9',
       V/'code/nativebuild63.py':'dd76371f3c6f1e8bccd494e4a32c4bc020f36253dedc7c93756139ade2b9e1c0',
       P/'tools/exe_entry.py':'1336da9be37c73207547b8ceef127c97f9635f074a324cf437011228fc413c37',
       U/'cue/entry.json':'d5e3f77e172ed83cd69205afb3035cce67163aade5403f7a49b31b3b873f1182',
       U/'fix/logic65.py':'a68ecbebabe5825bad9742416d43d7d019589dc2a62221350cfbd33a1e079d49',
       U/'support/tight65.py':'07d73acbef20f4810460bce74399cbab757a75228853dedd3afde0061584f543'}
    for p,h in fixed.items():assert sha(p)==h,p
    for name,h in read(U/'cue/entry.json')['signed'].items():
        assert sha(U/name)==h
        fixed[U/name]=h
    for k,n in [('perf','portable_perf'),('features','portable_features')]:
        p=U/n/'evidence.json'
        assert sha(p)==read(PACK/'registration.json')[k]
        fixed[p]=sha(p)
    return {p.relative_to(F).as_posix():h for p,h in fixed.items()}
def clean():
    assert sha(BASE)==BASHA
    with zipfile.ZipFile(BASE) as z:
        assert len(z.namelist())==len(set(z.namelist()))==96
        assert not any(n.endswith(('.jsonl','splits.json','.dat')) for n in z.namelist())
        orig={n:z.read(n) for n in z.namelist()}
    assert carrier.manifest(orig)==orig['SHA256SUMS.txt']
    assert read(U/'clients/c652/members65.json')=={n:H(v)for n,v in orig.items()}
    return orig
def confirm_selection(family):
    d=U/family/FAMILIES[family]
    s=read(d/'choice.json')
    assert s['name']==family and s['no_T_used'] and s['source']==REF
    assert s['order']==sha(d/'ranking.json') and sha(d/'menu.json')==read(d/'start.json')['menu']
    assert sha(d/'start.json')==s['begin'] and sha(d/'choice.json')==read(d/'complete.json')['selection']
    assert read(d/'ranking.json')['ordered'][0]['index']==s['fixed']
    assert s['params']==read(d/'menu.json')['parameters'][s['fixed']]
    return d,s
def get_weights(label,folds):
    assert label in FOLDNAMES+['full']
    if label=='full':indices=(list(range(551)),[],[])
    else:
        s,k=parts(label)
        indices=role(folds[s],k)
    obj,r,h=fitting(label,indices)
    assert read(LANE/'complete.json')['fits'][label]==h
    return obj,r
def adapt(files,obj,r,folder):
    # All changing trained resources are constructed by the official fold loader, never copied from another fold.
    layout=pathrun.layout('base',obj,folder)
    assert layout['archive']==sha(ZIP) and layout['fast']==r['part']['fast']
    for n,h in layout['changed'].items():
        assert sha(folder/n)==h
        if n!='fast.json':
            assert n in files and n.startswith('spanver/') and n.endswith('.json')
            files[n]=(folder/n).read_bytes()
    assert H(files['spanver/ranker_weights.json'])==layout['model']
    params=tuple(tuple(x)for x in obj['base']['fast'])
    assert digest(params)==layout['fast']
    # The human-readable _FAST_FACTORS belongs to the historical implementation. Discard unused slopes.
    n='spanver/evidence34.py'
    txt=files[n].decode('utf8')
    start=txt.index('# Interpretable ridge-logistic slopes')
    end=txt.index('def fast_vector',start)
    txt=txt[:start]+'# Fitted for this build only.\n_FAST_PARAMS = '+repr(params)+'\n\n'+txt[end:]
    assert txt.count('_FAST_PARAMS = ')==1 and '_FAST_FACTORS' not in txt
    seen=next(x for x in ast.parse(txt).body if isinstance(x,ast.Assign) and getattr(x.targets[0],'id','')=='_FAST_PARAMS')
    assert digest(ast.literal_eval(seen.value))==layout['fast']
    files[n]=txt.encode()
    return layout
def public_product(source):
    text=source.decode('utf8')
    old='from .model_features import ModelUnavailable\nfrom .model_score import HEAD_FILE, verify_model'
    new='from pathlib import Path\nHEAD_FILE = str(Path(__file__).with_name("model_head.json"))'
    assert text.count(old)==1
    text=text.replace(old,new).replace("    if backend=='model':\n",
        "    if backend=='model':\n        from .model_features import ModelUnavailable\n        from .model_score import verify_model\n")
    old="            backend='compact',method=method,**meta)))"
    assert text.count(old)==1
    text=text.replace(old,old+"\n        from .feat65 import summary\n        from .rule53 import NAME\n        result['meta'].update(summary(answer,document))\n        result['meta'].update(path=method,rule_variant=NAME)")
    assert text.index('    start = time.perf_counter()')<text.index('spans = select(')<text.index('spans = transform(')<text.index('result = attach(')<text.index("update(summary(answer,document))")<text.index('elapsed_ms=')
    return text.encode()
def adapter(family,name,param,scale_hash):
    mod=ENDPOINT[family]
    out='"""Integrated rule53. All coordinates are inclusive."""\n'
    out+='NAME = '+repr(name)+'\nPARAM = '+repr(tuple(param))+'\n'
    if scale_hash:
        out+=('from functools import lru_cache\n@lru_cache(maxsize=1)\ndef _scales():\n'
              '    import hashlib,zlib,json\n    from pathlib import Path\n'
              '    data=Path(__file__).with_name("calibration65.zlib").read_bytes()\n'
              '    if hashlib.sha256(data).hexdigest()!='+repr(scale_hash)+':raise ValueError("Unexpected rule53 weights")\n'
              '    return json.loads(zlib.decompress(data))\n')
    out+='def transform(spans,answer,document,*,after=None):\n    from . import '+mod+' as algorithm\n'
    more=''
    if family in ('duo','width','cue'):
        out+='    from .evidence34 import _FAST_PARAMS\n'
        more=',fast=(_FAST_PARAMS,_scales())' if scale_hash else ',fast=_FAST_PARAMS'
    call='transform' if family=='support' else 'restore'
    out+='    result=algorithm.'+call+'(spans,answer,document,PARAM'+more+')\n'
    out+='    return result if after is None else after(result,answer,document)\n'
    return out.encode()
def fitted_scale(label,r):
    d=U/'cuefit/a1'
    assert sha(d/'complete.json')==read(U/'cue/entry.json')['signed']['cuefit/a1/complete.json']
    assert sha(d/label/'complete.json')==read(d/'complete.json')['folds'][label]
    z=read(d/label/'complete.json')
    assert z['fit_rows']==r['fit_rows'] and z['model']==z['second']
    fn=d/label/'weights.z'
    assert sha(fn)==z['archive'] and digest(unpack(fn))==z['model']
    return fn.read_bytes()
def prepare_system(family,index,label,folds,box,orig,mode):
    assert mode in ('plain','index') and family in FAMILIES
    obj,r=get_weights(label,folds)
    d,s=confirm_selection(family)
    assert index==s['fixed'] or (label!='full' and index==s['nested'][label[:-1]][int(label[-1])])
    name='rule53-'+family+'-'+str(index)
    params=read(d/'menu.json')['parameters'][index]
    files=perf65.apply(orig) if mode=='index' else dict(orig)
    layout=adapt(files,obj,r,box/'base')
    scale=None
    if family=='cue':
        z=fitted_scale(label,r)
        files['spanver/calibration65.zlib']=z
        scale=H(z)
    copied={}
    for stage,keys in COMPONENTS.items():
        for key in keys:
            target='spanver/'+Path(key).name
            assert target not in files
            data=(U/key).read_bytes()
            files[target]=nonew(data,key)
            copied[key]=H(data)
        if stage==family:break
    files['spanver/product.py']=public_product(files['spanver/product.py'])
    files['spanver/rule53.py']=adapter(family,name,params,scale)
    files['spanver/feat65.py']=(U/'portable_features/feat65.py').read_bytes()
    files['README.txt']=('Исследовательская сборка '+name+'. Только для локальных проверок.\n'
        'Расчёт доли отражает текстовое копирование с привязкой к источнику. Авторство не определяется.\n'
        'Смещения Unicode в исходном ответе, первый символ равен 0, обе границы входят во фрагмент.\n'
        'Проверьте контрольную сумму перед запуском и сохраните исходную версию.\n\n').encode()+orig['README.txt']
    meta=dict(method=name,family=family,index=index,settings=params,fold=label,model=r['model'],fast=layout['fast'],
        gate=r['part']['gate'],D1=r['part']['D1'],ranker=layout['model'],scale=scale,history=sha(d/'choice.json'),
        route=mode,source_hashes=copied,baseline=BASHA,roles=dict(rule53='after select',mixture='sentence-copy-novelty-v1'))
    return files,meta
