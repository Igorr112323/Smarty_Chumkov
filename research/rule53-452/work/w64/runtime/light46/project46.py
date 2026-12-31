"""L46. Exact XGO-5 active fields and invariant sources. No evaluation code is imported."""
from pathlib import Path
import copy,math,json,sys
HERE=Path(__file__).resolve().parent
HOME=HERE.parent
W=HOME.parent
OLD=HOME/'light43'
LEGACY=HOME/'light38'
sys.path[:0]=[str(HERE),str(OLD),str(LEGACY),str(HOME)]
import adapter43 as prior
import adapter38 as parent
from adapter38 import b,exact_json,one,section,EDITS,TEST_SHA
from adapter43 import AUTH,F29,F41,TEST29
PLAN='49d05e2c58c31f56a19435ec52ac4931cacfadc7be69ff5607b781a725f73226'
ACTIVE_PATH=W/'qualification/port46/active/full.json'
NAME={'L46':'XGO-5'}
RECIPE={'L46':[-1,5,0,0,0,0]}
CORE={'L46':W/'xgo/core/spanver'}
MODULE={'L46':'xgo64'}
FULL={'L46':W/'xgo/models/XGO-5.json'}
FULL_SHA={'L46':'b5082d03c3aa0a96ced359348b5c521c2528309fdbd376a6bbccf7291592b683'}
NUM='f5c61d8979f5cba2d07eaff133315788b6f73fd0b46b105a2a6b76db1da268e6'
ACTIVE_SHA={'L46':'deb4b90dac6c54c4b71ce17d18c21483e0156082a2a517138e82e255f08e425f'}
NO_LF='ee900ebdcdca6310bbd3d09fd65b5746885f9da1619a9caf9bb29fa73280d772'
SRC={'L46':{**parent.SRC['L38'],'xgo64.py':'6ed3c2ce65e895485eddd54a0dd2d0e2ee91676bd0bc63118d3b6220968e8eb9'}}
REFERENCE={'L46':('light43','L43','XGJ-799','6bce9a361b6802e91699ed984b602cad910f7239db9522a96cf2189993bc00db','d75a8ea381ace2b84e32f48062c3e0dc4a51aafb3e3278685f8579979cb21576','6557db8ad0f577cdf5012206c545bb727a2f21ccb764f4992c8e951de3fd4ae3')}
ANCHORS={
    'plan.md':prior.PLAN,
    'adapter43.py':'817f32312a567298fb625b4e97ced2a86c09bfcfec61cda886efe4bc09497ddf',
    'build43.py':'29f3c7ccb29888c8ee69958694e3b15ea9fb2209ad1556eaf2da602592d7ea12',
    'audit-main/summary.json':'0215f66e1d61ece6bd7a16c37b737c921d2f07a93f1916d962a579811a0638f8',
    'edges/edge.json':'ec35fea7c804343e27dbb889466acf6752ae69f89c64a6c6b2a597b4ba248920',
    'compliance/envelopes.json':'05b7b74bd938878c9b031921c7e777b16e9d7f1b6751f6da2288106aeba01140',
    'decisions/summary.json':'0f3f53d71e73fd6668edb0336f83d59de9e6837f536560937aaeeb4c4bef7658'}
TRANSPORT={'qualification/port46/active/full.json':ACTIVE_SHA['L46'],
    'xgo/models/full.json':NUM,'xgo/xgo64.py':SRC['L46']['xgo64.py']}
def require():
    if not __debug__:raise RuntimeError('Assertions must be enabled')
    prior.require()
    parent.require()
    assert b.shafile(HERE/'plan.md')==PLAN
    assert all(b.shafile(OLD/k)==v for k,v in ANCHORS.items())
    assert all(b.shafile(W/k)==v for k,v in TRANSPORT.items())
    root=CORE['L46']
    assert {p.name:b.shafile(p)for p in root.glob('*.py')}==SRC['L46']
    assert b.shafile(FULL['L46'])==FULL_SHA['L46']
    text=b.read(root/'xgo64.py').decode()
    for line in ('BASE=(1,2,1,1,2,0)','assert BASE==j.menu64()[799]',
        'return basic+(j.decide_one(control,BASE),),','if a<0:return controls[k]',
        'if only is not None and i!=only:continue','model,-1 if rec[0]<0 else rec[1])'):
        assert text.count(line)==1
def origin(mode):
    import compactexe64 as exe
    require()
    lab,k,name,pin,h,act=REFERENCE[mode]
    selected=json.loads(b.read(OLD/'first/L43/selected.json'))
    root=OLD/selected['path']
    assert root==OLD/'first'/k/'product'/name/k/'standard'
    assert b.shafile(root/b.PACKED)==pin==selected['sha256']
    assert b.shafile(root/'receipt.json')==h==selected['receipt']
    assert selected['checked'] and selected['deterministic'] and selected['shell']['files_ok']==86
    meta=exe.validate(root,pin)
    assert meta['l43']['edits']==F41 and meta['l41']['edits']==F41
    assert meta['reduction']['active']==act and meta['reduction']['recipe']==parent.RECIPE['L38']
    assert meta['plugin']['spanver/plugin64.py']=='4983a0609428215d580e79a49a69472edd32cd793147eb18245df183aee2b47b'
    assert meta['product']=='ce907b7e36a1e0672392bba80c00a72eb66144fe99185b1c06f752bb3dd47de8'
    return root,meta
def checksum(value):return b.sha(exact_json(value))
def project(mode,source):
    if mode not in NAME or type(source) is not dict or source.get('recipe')!=RECIPE[mode] or exact_json(source['recipe'])!=exact_json(RECIPE[mode]):
        raise ValueError('Expected signed XGO-5 recipe')
    if 'conv' not in source or type(source['conv']) is not list:
        raise ValueError('Expected convolution archive')
    base={k:v for k,v in source.items() if k!='conv'}
    base['recipe']=parent.RECIPE['L38']
    old,note=parent.project('L38',base)
    active=dict(sorted(dict(old,recipe=source['recipe']).items()))
    note.update(full=checksum(source),active=checksum(active),recipe=RECIPE[mode],head=NAME[mode],xgj_parent=checksum(base))
    note['retained'].update(recipe=checksum(source['recipe']))
    note['omitted'].update(conv=checksum(source['conv']))
    restored=dict(sorted(dict(base,conv=source['conv'],recipe=source['recipe']).items()))
    assert exact_json(restored)==exact_json(source)
    assert exact_json(dict(active,recipe=parent.RECIPE['L38']))==exact_json(old)
    return active,note
def active(mode):
    require()
    raw=b.read(FULL[mode])
    full=json.loads(raw)
    assert exact_json(full)==raw and b.sha(raw)==FULL_SHA[mode]
    assert exact_json({k:v for k,v in full.items()if k!='recipe'})==b.read(W/'xgo/models/full.json')
    values,note=project(mode,full)
    assert note['xgj_parent']==parent.FULL_SHA['L38']
    assert note['full']==FULL_SHA[mode] and note['active']==ACTIVE_SHA[mode]
    assert exact_json(values)==b.json_bytes(values)==b.read(ACTIVE_PATH)
    assert b.sha(exact_json(values)[:-1])==NO_LF
    assert exact_json(dict(values,recipe=parent.RECIPE['L38']))==b.read(W/'transport799/active/full.json')
    return values,note
if __name__=='__main__':
    from budget128 import task_limits
    usage=task_limits()
    x,info=active('L46')
    print('L46',len(exact_json(x)),info['active'],info['omitted']['conv'],usage(),flush=True)
