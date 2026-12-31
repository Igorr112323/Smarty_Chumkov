"""Specialization of a single registered XP score. All source heads must be supplied."""
from pathlib import Path
import sys,json,math,ast
HOME=Path(__file__).resolve().parent
sys.path.insert(0,str(HOME))
from bundle64 import sha,shafile,wrapper,read
from codec64 import exact_json
from compute64 import exact
import xmadapter64 as xm,fastxm64 as fast,cut64
from xmadapter64 import header
PLAN='c003a340b40d5593653aaaf27e26e383e407e7fd4b3302bedfa5899b1e3744ed'
PREVIOUS='2fb8d3c0bf037d5ccc75f809135dcbfc8bb9df402933385a1718590f367d72e8'
WEIGHTS='b185bab05c360e58eade48b18f7d3bc69fa3684b433254842f38be7ba00f47b4'
SOURCES={**xm.SOURCES,'xp64.py':'6b5dfc690aa8092633663f721729749b18d1dd1966e16733773ceea3e95fa4df'}
LINK=sha(exact_json(SOURCES))
RECIPE=[12,0,.70,3]
def require():
    assert shafile(HOME/'plan-p3.md')==PLAN and shafile(HOME/'plan-xp.md')==PREVIOUS
    assert shafile(HOME/'cut64.py')=='a3807d72a877c649ba016c7e6ebd3a2b1acabb661d2527b356afed95adbad5d7'
    cut64.require()
def common_xm(model):
    return dict({k:v for k,v in model.items() if k!='forest'},recipe=xm.RECIPE)
def example():
    require()
    files,previous=xm.example()
    root=HOME.parent/'xp'
    files['xp64.py']=read(root/'xp64.py')
    assert sha(files['xp64.py'])==SOURCES['xp64.py']
    files['plugin64.py']=b'from .xp64 import infer64\n'
    data=read(root/'models/XP-2982.json')
    assert sha(data)==WEIGHTS
    model=json.loads(data)
    assert model['recipe']==RECIPE and data==exact_json(model)
    assert exact_json(common_xm(model))==exact_json(previous)
    return files,model
def check(model,mode):
    if mode not in ('P3',):raise ValueError(mode)
    if model.get('recipe')!=RECIPE:raise ValueError('Expected XP [12,0,.70,3]')
    _,common=xm.check(common_xm(model))
    forest=model['forest']
    if set(forest)!=set('ETW'):raise ValueError('All extra head sources must be supplied')
    def finite(v):return type(v) in (float,int) and math.isfinite(v)
    for role,(bias,trees) in forest.items():
        if not finite(bias) or len(trees)!=72:raise ValueError('Unexpected tree count for '+role)
        for tests,leaf in trees:
            if len(tests) not in (0,1,2) or len(leaf)!=2**len(tests) or not all(finite(v) for v in leaf):raise ValueError('Depth mismatch')
            if not all(type(j) is int and 0<=j<103 and finite(c) for j,c in tests):raise ValueError('Invalid split')
    active=dict(model,forest={'W':forest['W']})
    return active,dict(full=sha(exact_json(model)),active=sha(exact_json(active)),common_xm=common['full'],
        retained={**{k:sha(exact_json(v)) for k,v in active.items() if k!='forest'},
            **{'forest.'+k:sha(exact_json(v)) for k,v in active['forest'].items()}},
        omitted={'forest.'+k:sha(exact_json(v)) for k,v in forest.items() if k not in active['forest']},
        recipe=model['recipe'],method=[True,.5,1.,.2,.2],trees=72)

SCORE=r'''def _new64(sample,model,on,whole):
    x=sample[2]
    old=_logit(x,model['whole'])
    new=_eval64(x,model['forest']['W'])
    constant=((),(),((old+new)*.5,))
    return _choose(sample,dict(model,whole=constant),on,whole,((True,.5,1.,.2,.2),))[0]

'''
def linked(sources,mode):
    if mode not in ('P3',):raise ValueError(mode)
    if any(sha(sources['spanver/'+n])!=h for n,h in SOURCES.items()):raise ValueError('Changed XP source')
    if sources['spanver/plugin64.py']!=b'from .xp64 import infer64\n':raise ValueError('Changed XP wrapper')
    tree,detail=fast.optimize(*xm.linked(sources,'U2'),True)
    s=tree['spanver/plugin64.py'].decode('utf8')
    xp=sources['spanver/xp64.py'].decode('utf8')
    original=xm.segment(xp,'def _eval(features,network):','def _change(')
    adapted=exact(original,'def _eval(','def _eval64(')
    verified=ast.parse(adapted)
    verified.body[0].name='_eval'
    assert ast.dump(verified)==ast.dump(ast.parse(original))
    s=exact(s,'def _select64(',adapted+'\n'+SCORE+'def _select64(')
    s=exact(s,'return gate,_choose(sample,model,out,whole,((True,.5,1.,.2,.2),))[0]',
        'return gate,_new64(sample,model,out,whole)')
    s=exact(s,"tuple(model['recipe'])!=(12,.70,7)","tuple(model['recipe'])!=(12,0,.70,3)")
    s=exact(s,'different XM recipe','different XP recipe')
    compile(s,'xp-specialized.py','exec')
    tree['spanver/plugin64.py']=s.encode('utf8')
    return tree,dict(detail,sources={k:sha(b) for k,b in tree.items()},allowed_recipe=RECIPE,
        xp_plan=PLAN,forest=['W'],whole_weight=.5,threshold='strict-greater',depth=[0,1,2],trees=72,source_eval=sha(original.encode('utf8')),adapted_eval=sha(adapted.encode('utf8')),previous_plan=PREVIOUS)
