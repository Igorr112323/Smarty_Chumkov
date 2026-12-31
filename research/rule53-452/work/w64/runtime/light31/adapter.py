"""Static, recoverable specialization of the XX-1208 score and optional F29 edit evidence."""
from pathlib import Path
import sys,math,textwrap,ast,json
HERE=Path(__file__).resolve().parent
HOME=HERE.parent
W=HOME.parent
sys.path[:0]=[str(HOME),str(HERE)]
import bundle64 as b, p3adapter64 as xp,codec64
from codec64 import exact_json
PLAN='c1dfcff9cd88339c793ed2b9a85445131d10c6fd94d0556648908ccd80f96cac'
RECIPE=[2,1,1,0,1,1,2]
EDITS=W/'edits/adjust.py'
EDITS_SHA='91f351b39d54bec021bf5778f09f353e7b286d099f48d39a767776ae1f66ea8c'
TEST_SHA='be0345f2378a0cba95f1ec247779af6ab513b77691614d5cd818d3c6e455c888'
XX=W/'xx/core/spanver'
FULL=W/'xx/models/XX-1208.json'
FU_SHA='6e2b573a4867e4e2eae5ce92cfdf58e2150189c7f7dd138bbd207e7e4a934756'
ORIGINAL='dfe0071c8d33ba317acaa3131f626a0bbff817c605bf35a16e1d1f1965c28b90'
SRC={**xp.SOURCES,'xx64.py':ORIGINAL,'__init__.py':'e364931a8afff672985ee99f795e6d8b20ff33c55d71d757ec211ec6689b3c19',
     'entry63.py':b.wrapper.E2_SOURCE,'locate.py':'77dfef4cf288de2f91c9ad3cc3b46121af4f86250753a235f7df728ea0d77df6',
     'module.py':'ae0d12f80a2d6aaef2d7000a11d6b3a7e06b009123cf6e91956b3f1c7366857c',
     'types.py':'abdc68e07cbc79a2f524bf6f9142bae15544a6d43c57a8549145662e5e4b0c0a'}
def check():
    assert __debug__ and b.shafile(HERE/'plan.md')==PLAN
    assert b.shafile(EDITS)==EDITS_SHA and b.shafile(EDITS.with_name('edcheck.py'))==TEST_SHA
    assert b.shafile(W/'xx/xx64.py')==ORIGINAL and b.shafile(FULL)==FU_SHA
    assert {p.name:b.shafile(p) for p in XX.glob('*.py')}==SRC
    assert b.shafile(HOME/'light29/adapter.py')=='97fe30ed008961515ed9de065f43f1bca586f3c053cc71d533618f131c4e40d5'
    xp.require()
def one(s,old,new):
    if s.count(old)!=1:raise ValueError(('Expected unique source context',old[:72],s.count(old)))
    return s.replace(old,new)
def section(s,a,z):
    i=s.index(a)
    return s[i:s.index(z,i)]
def project_xx(source):
    """Project one explicitly supplied full numerical model. No fitted state is loaded here."""
    if set(source)!={'conditional','forest','heads','hist','locator','recipe','theta','whole'}:
        raise ValueError('Unexpected numerical schema')
    if source.get('recipe')!=RECIPE:raise ValueError('Only XX-1208 is supported')
    pair=source['locator']
    def row42(row):
        return type(row) is list and len(row)==42 and all(type(v) in (int,float) and math.isfinite(v) for v in row)
    if not isinstance(pair,list) or len(pair)!=2:raise ValueError('Expected two locator branches')
    for rank,heads in pair:
        if not row42(rank) or len(heads)!=2:raise ValueError('Unexpected locator dimensions')
        if not all(len(h)==3 and all(row42(values) for values in h) for h in heads):
            raise ValueError('Invalid locator head')
    previous=dict(source,recipe=[12,0,.70,3])
    previous.pop('locator')
    active,note=xp.check(previous,'P3')
    rank,heads=pair[1]
    out=dict(source,forest=active['forest'],locator=[None,[rank,[None,heads[1]]]])
    if exact_json(dict(out,locator=pair,forest=source['forest']))!=exact_json(source):raise ValueError('Unexpected projection')
    result=dict(full=b.sha(exact_json(source)),active=b.sha(exact_json(out)),common_xp=note['full'],
        retained={**{n:b.sha(exact_json(v)) for n,v in out.items() if n not in ('forest','locator')},
             'forest.W':note['retained']['forest.W'],'locator.1.rank':b.sha(exact_json(rank)),
             'locator.1.heads.1':b.sha(exact_json(heads[1]))},
        omitted={**note['omitted'],'locator.0':b.sha(exact_json(pair[0])),'locator.1.heads.0':b.sha(exact_json(heads[0]))},
        recipe=RECIPE,trees=72)
    return out,result
def add_edits(source,plugin,where):
    assert where in ('product','plugin')
    original=b.read(EDITS).decode('utf8')
    factory='\n@lru_cache(maxsize=1)\ndef _adjust_factory64():\n'+textwrap.indent(original,'    ')+'\n    return adjust64\n\n'
    func=ast.parse(factory).body[0]
    assert ast.dump(ast.Module(body=func.body[:-1],type_ignores=[]))==ast.dump(ast.parse(original))
    anchor='def _run_plugin64(a, d, cfg):'
    if where=='product':source=one(source,anchor,factory+anchor)
    else:plugin+='\nfrom functools import lru_cache\n'+factory
    trigger='    events = tuple(events)\n    totals = [0.0] * 5'
    condition="    if intervals and ('не' in a or _DEC.search(a)):\n"
    if where=='plugin':condition+='        from .plugin64 import _adjust_factory64\n'
    assert "_DEC = _rt64_compile(" in source
    source=one(source,trigger,'    events = tuple(events)\n'+condition+
      '        intervals, events = _adjust_factory64()(d, a, intervals, events)\n    totals = [0.0] * 5')
    return source,plugin
def private_helpers(source):
    # The selected control is XP-2982. Preserve all of its candidate intervals
    # and the exact order. Other controls may alter global IDs, never their order.
    body=('import math,re\nfrom types import SimpleNamespace as _NS\n'+
         section(source,'BROAD=','CONTROLS=')+section(source,'_PUNCT=','def prep64(')+
         section(source,'def _summaries(','def _control(')+
         section(source,'def _options(','def _profile(')+
         section(source,'def _decision(','def decide64('))
    body=one(body,'xm.proof.agree(((l,h),),state[1],state[5],2)','agree(((l,h),),state[1],state[4],2)')
    assert all(s not in body for s in ('xm.','xp.','state[5]'))
    body+=(
       'def profile(a,pair,state,base,model,context):\n'
       '    b,words=pair\n'
       '    intervals,shapes=_layout(a,b)\n'
       '    rec=(b["coords"],None,intervals,shapes)\n'
       '    order,spans=_options(state,rec,((base,True),))\n'
       '    profile=(((),(),order[0]),spans,{})\n'
       '    if len(order[0])==1:return profile\n'
       '    if context[1] is None:context[1]=_support(clean_document(context[0]))\n'
       '    rec=(b["coords"],contrasts(words,context[1]),intervals,shapes)\n'
       '    matrix=_risk_matrix(rec,spans)\n'
       '    whole=[row[0] for row in shapes]\n'
       '    rank,heads=model["locator"][1]\n'
       '    scores=logits(rec,rank,heads[1])\n'
       '    profile[2][1,1,0]=_expected(scores,whole,BROAD[0],matrix)\n'
       '    return profile\n'
       'def predict(a,pair,state,base,model,context):\n'
       '    return _decision(profile(a,pair,state,base,model,context),model["recipe"])\n'
       'return _NS(support=_support,record=record,profile=profile,decision=_decision,predict=predict)\n')
    return '\ndef _xx_factory64(ground,agree,clean_document):\n'+textwrap.indent(body,'    ')+'\n'
def add_xx(source,plugin):
    original=b.read(XX/'xx64.py').decode('utf8')
    plugin=one(plugin,'Public XP interface.','Public XX interface.')+private_helpers(original)
    hook='        def _select64(a, state, x, margin, model):'
    source=one(source,hook,
        '        @lru_cache(maxsize=1)\n'
        '        def _xx64():\n'
        '            from .plugin64 import _xx_factory64\n'
        '            ent, _, agree = _bindings64()\n'
        '            return _xx_factory64(ent._lib_ground, agree, clean_document)\n\n'
        '        def _select64(a, state, x, margin, model, context, pair):')
    source=one(source,'            return (gate, _new64(sample, model, out, whole))',
        '            base = _new64(sample, model, out, whole)\n'
        '            if len(base) == 1 and not m[1] and not m[2]:\n'
        '                return (gate, _xx64().predict(a, pair, state, base, model, context))\n'
        '            return (gate, base)')
    for old,new in [
        ('def part64(a, pair, events, model, fast=False):','def part64(a, pair, events, model, context, fast=False):'),
        ('(gate, out) = _select64(a, state, x, margin, model)','(gate, out) = _select64(a, state, x, margin, model, context, pair)'),
        ('def effective64(a, pair, events, model):','def effective64(a, pair, events, model, context):'),
        ('part64(a, pair, events, model, True)','part64(a, pair, events, model, context, True)'),
        ("if tuple(model['recipe']) != (12, 0, 0.7, 3):","if tuple(model['recipe']) != (2, 1, 1, 0, 1, 1, 2):"),
        ('raise ValueError(_L64[76])',"raise ValueError('Expected XX-1208 recipe')"),
        ('            for (pair, events) in blocks:','            context = [doc, None]\n            for (pair, events) in blocks:'),
        ('effective64(answer, pair, events, model)','effective64(answer, pair, events, model, context)')]:
        source=one(source,old,new)
    return source,plugin
def transform(product,bridge,oldmeta,name,envelope,where,xx):
    old=product.decode('utf8')
    s=old
    plugin=bridge.decode('utf8')
    for key,tag,v in [('NAME','name',name),('NUMERIC_SHA','model_json',envelope['model_json']),
                      ('MODEL_SHA','model_packed',envelope['model_packed'])]:
        prefix=key+' = '
        s=one(s,prefix+repr(oldmeta[tag]),prefix+repr(v))
    if xx:s,plugin=add_xx(s,plugin)
    s,plugin=add_edits(s,plugin,where)
    for start,end in [('def _long(','def _compact('),('def _compact(','def predict('),
                      ('def _stream(','def _short('),('def _describe(','    return result\n')]:
        assert section(s,start,end)==section(old,start,end)
    for filename,body in [('product',s),('plugin64',plugin)]:compile(body,'spanver/'+filename+'.py','exec',dont_inherit=True,optimize=0)
    return s.encode('utf8'),plugin.encode('utf8')
