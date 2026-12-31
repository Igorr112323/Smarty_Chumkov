"""Recipe-specific projections with no access to texts, folds, labels or predictors."""
from pathlib import Path
import math,ast,sys,json,importlib.util
HERE=Path(__file__).resolve().parent
HOME=HERE.parent
W=HOME.parent
sys.path[:0]=[str(HOME),str(HERE)]
import bundle64 as b,p3adapter64 as xp,codec64
from codec64 import exact_json
def _previous():
    file=HOME/'light31/adapter.py'
    assert b.shafile(file)=='81e014ad283541640cacfe7cee5689b1e896787c68e23030c620c2bb144d4984'
    spec=importlib.util.spec_from_file_location('_old31',file)
    module=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module
previous=_previous()
EDITS,EDITS_SHA,TEST_SHA=previous.EDITS,previous.EDITS_SHA,previous.TEST_SHA
one,section=previous.one,previous.section
PLAN='283898d638bc49c6dc859b8ddc771bbf131eafc402ba36ca096718b8f3bcea1f'
assert __debug__ and b.shafile(HERE/'plan.md')==PLAN
NAME={'L33':'XGD-523','L34':'XZ-2901','L35':'XGA-159'}
MODULE={'L33':'xgd64','L34':'xz64','L35':'xga64'}
RECIPE={'L33':[0,0,2,0,2,2,3],'L34':[1,2,2,0,2,1,1],'L35':[0,12,0,.70,2,3]}
CORE={k:W/v/'spanver'for k,v in {'L33':'xgd/core','L34':'xz/transport','L35':'xga/core'}.items()}
FULL={k:CORE[k].parent.parent/'models'/(n+'.json')for k,n in NAME.items()}
FULL_SHA={'L33':'6d82573936d05690681ff96a7f49deda1db3db8c55340778a758dd177f3421bc',
     'L34':'4d15bff53f19b2d75562f2902f91668e59f20d0fe2a0f073410a06bb9a92dc59',
     'L35':'81c25b16f326b530c50d845b4d8107d3cd5796f9f6a672e69f6ba4f59438545e'}
ACTIVE_SHA={'L33':'a2322bad9fc763a844220849af754b3eb21dde9812bed87b2bd08c7e1e0dfe7b',
     'L34':FULL_SHA['L34'],'L35':'3b0f9fecb631e4bf3bf406f0821a9500fb2345207fa8854eab642bedd90fbafc'}
GA={'xga64.py':'06c2746f52aeaf9f76f4377edef66f44bbb1e154d2f85917f50ca70db1d435b6'}
GD={'xgd64.py':'22a45d85537816d3d305756664d807716d5d86b3272fad9fb2fabf1f6082776f'}
Z={'xz64.py':'7a99076894ec0d186b4ab3c953446d665eb7eee358ce5683912bdd2090b6ae85',
   'coding64.py':'398801419d29c4ad25a3f475c6e74c4c5f7ea0e8cdeab4359156c850d520f091',
   'motifs64.py':'28a7aba1b97f32d150401ce85f65f6c397d7676a782d70c665c3257b1a5066d2'}
SRC={'L33':{**previous.SRC,**Z,**GA,**GD},'L34':{**previous.SRC,**Z},'L35':{**previous.SRC,**GA}}
def check():
    previous.check()
    for k in NAME:
        assert b.shafile(FULL[k])==FULL_SHA[k]
        assert {p.name:b.shafile(p)for p in CORE[k].glob('*.py')}==SRC[k], k
def sha(v):return b.sha(exact_json(v))
def number(v):
    return type(v)in(int,float) and math.isfinite(v)
def row(v,n):
    return type(v)is list and len(v)==n and all(map(number,v))
def validate_switch(x,n):
    m,r,t,u=x
    if not row(m,n) or not row(r,n) or not all(type(z)is list and len(z)==5 and all(row(a,n+1)for a in z)for z in (t,u)):
        raise ValueError('Invalid XZ projection')
def _xz(model):
    if set(model)!={'conditional','forest','heads','hist','recipe','schema','switch','theta','whole','xx'} or model['schema']!='xz64.1':
        raise ValueError('Unexpected XZ active schema')
    common={k:v for k,v in model.items() if k not in ('xx','schema','switch')}
    ext=dict(common,recipe=xp.RECIPE)
    xp.xm.check(xp.common_xm(ext))
    if set(ext['forest'])!={'W'}:raise ValueError('XZ must already have been reduced to forest.W')
    bias,trees=ext['forest']['W']
    if not number(bias) or len(trees)!=72:raise ValueError('Bad XP network')
    for tests,leaf in trees:
        if len(tests)not in (0,1,2) or not row(leaf,1<<len(tests)):raise ValueError('Unexpected forest depth')
        if any(type(i)is not int or i not in range(103) or not number(t)for i,t in tests):raise ValueError('Invalid cut')
    rank,head=model['xx']
    if not row(rank,42) or len(head)!=3 or not all(row(a,42)for a in head):raise ValueError('Invalid XX head')
    validate_switch(model['switch'],52)
    return dict(model),dict(common_xp_active=sha(ext),retained={k:sha(v) for k,v in model.items()},omitted={})
def project(mode,source):
    if mode not in NAME or type(source)is not dict or exact_json(source.get('recipe'))!=exact_json(RECIPE[mode]):
        raise ValueError('Expected a registered technical recipe')
    digest=sha(source)
    if mode=='L34':
        out,result=_xz(source)
    else:
        omit=('law','schema','xz') if mode=='L33' else ('qda',)
        if not all(k in source for k in omit):raise ValueError('Incomplete source')
        parent={k:v for k,v in source.items()if k not in omit}
        reduced,info=previous.project_xx(dict(parent,recipe=previous.RECIPE))
        out={k:v for k,v in source.items()if k not in omit}
        out.update(locator=reduced['locator'],forest=reduced['forest'])
        result=dict(common_xp=info['common_xp'],retained=dict(info['retained'],recipe=sha(out['recipe'])),
              omitted={**info['omitted'],**{k:sha(source[k])for k in omit if k!='xz'}})
        result['common_xp_active']=sha(dict({k:v for k,v in out.items()if k!='locator'},recipe=xp.RECIPE))
        if mode=='L33':
            if source['schema']!='xz64.1':raise ValueError('Unexpected XGD numerical schema')
            for j,(head,n) in enumerate(zip(source['xz'],(22,52,66,52,14),strict=True)):
                validate_switch(head,n)
                result['retained' if j==1 else 'omitted']['xz.'+str(j)]=sha(head)
            out['xz']=[None,source['xz'][1],None,None,None]
        if exact_json(dict(source,**{k:out[k]for k in out if k not in ('forest','locator','xz')}))!=exact_json(source):
            raise ValueError('Unexpected numerical mutation')
    if sha(source)!=digest:raise ValueError('Source mutated')
    record=dict(result,full=digest,active=sha(out),recipe=source['recipe'],trees=72,head=NAME[mode])
    return out,record
def active(mode):
    data=b.read(FULL[mode])
    full=json.loads(data)
    assert exact_json(full)==data and b.sha(data)==FULL_SHA[mode]
    out,note=project(mode,full)
    assert note['active']==ACTIVE_SHA[mode] and note['full']==FULL_SHA[mode]
    if mode!='L34':assert note['common_xp']==xp.WEIGHTS
    assert b.shafile(W/'xp/models/XP-2982.json')==xp.WEIGHTS
    assert note['common_xp_active']==xp.check(json.loads(b.read(W/'xp/models/XP-2982.json')),'P3')[1]['active']
    return out,note
if __name__=='__main__':
    from budget128 import task_limits
    usage=task_limits()
    check()
    for mode in NAME:
        model,record=active(mode)
        print(mode,record['active'],record['common_xp_active'],len(exact_json(model)))
    print(usage())
