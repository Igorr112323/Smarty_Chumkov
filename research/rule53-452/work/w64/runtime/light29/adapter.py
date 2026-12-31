"""Static, recoverable specialization of the XU-4843 score and optional F29 edit evidence."""
from pathlib import Path
import sys,math,textwrap,ast,json
HERE=Path(__file__).resolve().parent
HOME=HERE.parent
W=HOME.parent
sys.path[:0]=[str(HOME),str(HERE)]
import bundle64 as b, p3adapter64 as xp,codec64
from codec64 import exact_json
PLAN='24054e96e36ceff666ed830aad0c6fe03a1e58ed718ee904b03084872314caf3'
RECIPE=[1,12,0,.70,3]
EDITS=W/'edits/adjust.py'
EDITS_SHA='91f351b39d54bec021bf5778f09f353e7b286d099f48d39a767776ae1f66ea8c'
TEST_SHA='be0345f2378a0cba95f1ec247779af6ab513b77691614d5cd818d3c6e455c888'
XU=W/'xu/core/spanver'
FULL=W/'xu/models/XU-4843.json'
FU_SHA='5add8ea9bc502050776a33325627ff7b02fafff06b95ea1b09b4bafbe6ac3b4d'
ORIGINAL='3300d7287315238254e236b95c32537b2f642d39449286b817d42a36a2f2711e'
SRC={**xp.SOURCES,'xu64.py':ORIGINAL,'__init__.py':'e364931a8afff672985ee99f795e6d8b20ff33c55d71d757ec211ec6689b3c19',
     'entry63.py':b.wrapper.E2_SOURCE,'locate.py':'77dfef4cf288de2f91c9ad3cc3b46121af4f86250753a235f7df728ea0d77df6',
     'module.py':'ae0d12f80a2d6aaef2d7000a11d6b3a7e06b009123cf6e91956b3f1c7366857c',
     'types.py':'abdc68e07cbc79a2f524bf6f9142bae15544a6d43c57a8549145662e5e4b0c0a'}
def check():
    assert __debug__ and b.shafile(HERE/'plan.md')==PLAN
    assert b.shafile(EDITS)==EDITS_SHA and b.shafile(EDITS.with_name('edcheck.py'))==TEST_SHA
    assert b.shafile(W/'xu/xu64.py')==ORIGINAL and b.shafile(FULL)==FU_SHA
    assert {p.name:b.shafile(p) for p in XU.glob('*.py')}==SRC
    xp.require()
def one(s,old,new):
    if s.count(old)!=1:raise ValueError(('Expected unique source context',old[:72],s.count(old)))
    return s.replace(old,new)
def section(s,a,z):
    i=s.index(a)
    return s[i:s.index(z,i)]
def project_xu(source):
    """Input must contain the full numerical fold model and its fixed recipe. No fitted state is read here."""
    if set(source)!={'conditional','forest','heads','hist','joint','recipe','theta','whole'}:
        raise ValueError('Unexpected numerical schema')
    if source.get('recipe')!=RECIPE:raise ValueError('Only XU-4843 is supported')
    pair=source['joint']
    if not isinstance(pair,list) or len(pair)!=2:raise ValueError('Expected two joint heads')
    for head in pair:
        if list(map(len,head))!=[54,54,55,55,69,69,70]:raise ValueError('Unexpected joint dimensions')
        if not all(type(v) in (int,float) and math.isfinite(v) for row in head for v in row):
            raise ValueError('Invalid coefficient')
    previous=dict(source,recipe=[12,0,.70,3])
    previous.pop('joint')
    active,note=xp.check(previous,'P3')
    out=dict(source,forest=active['forest'],joint=[None,pair[1]])
    if exact_json(dict(out,joint=pair,forest=source['forest']))!=exact_json(source):raise ValueError('Unexpected projection')
    result=dict(full=b.sha(exact_json(source)),active=b.sha(exact_json(out)),common_xp=note['full'],
         retained={**{n:b.sha(exact_json(v)) for n,v in out.items() if n not in ('forest','joint')},
                   'forest.W':note['retained']['forest.W'],'joint.1':b.sha(exact_json(pair[1]))},
         omitted={**note['omitted'],'joint.0':b.sha(exact_json(pair[0]))},recipe=RECIPE,trees=72)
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
def pieces(original):
    ns=section(original,'_NEG=frozenset','def prep64(doc,answer):')
    ns=ns.replace('xm.cost.base.','base.')
    ns+=('def _features(a,pair,state,ch,r,pieces):\n'
         '    b,words=pair\n'
         '    bounds,m,local,_,ev=state\n')
    ns+=section(original,'    size=len(pieces);n=len(words)','def _z(r):')
    ns=one(ns,'return (state,r,x),(quant(summary),tuple(ux),tuple(spans))','return (quant(summary),tuple(ux),tuple(spans))')
    ns+=section(original,'def _joint(features,r,head):','def _gate(old,joint):')
    assert ns.count('xm.')==sum(ns.count('xm.'+k) for k in ('_mean','_longest','_round','_logit','HEDGE','EXACT','REF','DISCOURSE'))
    ns=ns.replace('xm.','')
    # No transfer of a model or data into the closure. These are only functions, patterns and constants.
    ns+=(
      'def _choice(state,spans,score):\n'
      '    _,d,q=score\n'
      '    first=max(range(len(q)),key=q.__getitem__)\n'
      '    if d<=math.log(q[first])-.5:\n'
      '        return tuple(agree((spans[first],),state[1],state[4],2))\n'
      '    return ()\n'
      'def _predict(a,pair,state,ch,r,model,context):\n'
      '    if context[1] is None:context[1]=_index(clean_document(context[0]))\n'
      '    sample=_features(a,pair,state,ch,r,_facts(pair,state[4],context[1]))\n'
      '    return _choice(state,sample[2],_joint(sample,r,model["joint"][1]))\n'
      'return _rt64_NS(index=_index,facts=_facts,features=_features,joint=_joint,choice=_choice,predict=_predict)\n')
    return ('@lru_cache(maxsize=1)\ndef _xu64():\n'
            '    ent,_,agree=_bindings64()\n'
            '    base=ent._lib_ground\n'+textwrap.indent(ns,'    ')+'\n')
def add_xu(source,plugin):
    original=b.read(XU/'xu64.py').decode('utf8')
    hook='        def _select64(a, state, x, margin, model):'
    source=one(source,hook,textwrap.indent(pieces(original),'        ')+
             '        def _select64(a, state, x, margin, model, context, pair, ch):')
    source=one(source,'            whole = _whole(state)\n            sample = (state, margin, x)',
        '            best = _xu64().predict(a, pair, state, ch, margin, model, context)\n'
        '            if best:\n'
        '                return (gate, best)\n'
        '            whole = _whole(state)\n            sample = (state, margin, x)')
    for old,new in [
        ('def part64(a, pair, events, model, fast=False):','def part64(a, pair, events, model, context, fast=False):'),
        ('(gate, out) = _select64(a, state, x, margin, model)','(gate, out) = _select64(a, state, x, margin, model, context, pair, ch)'),
        ('def effective64(a, pair, events, model):','def effective64(a, pair, events, model, context):'),
        ('part64(a, pair, events, model, True)','part64(a, pair, events, model, context, True)'),
        ("if tuple(model['recipe']) != (12, 0, 0.7, 3):","if tuple(model['recipe']) != (1, 12, 0, 0.7, 3):"),
        ('raise ValueError(_L64[76])',"raise ValueError('Expected XU-4843 recipe')"),
        ('            for (pair, events) in blocks:','            context = [doc, None]\n            for (pair, events) in blocks:'),
        ('effective64(answer, pair, events, model)','effective64(answer, pair, events, model, context)')]:
        source=one(source,old,new)
    return source,one(plugin,'Public XP interface.','Public XU interface.')
def transform(product,bridge,oldmeta,name,envelope,where,xu):
    old=product.decode('utf8')
    s=old
    plugin=bridge.decode('utf8')
    for key,tag,v in [('NAME','name',name),('NUMERIC_SHA','model_json',envelope['model_json']),
                      ('MODEL_SHA','model_packed',envelope['model_packed'])]:
        prefix=key+' = '
        s=one(s,prefix+repr(oldmeta[tag]),prefix+repr(v))
    if xu:s,plugin=add_xu(s,plugin)
    s,plugin=add_edits(s,plugin,where)
    for start,end in [('def _long(','def _compact('),('def _compact(','def predict('),
                      ('def _stream(','def _short('),('def _describe(','    return result\n')]:
        assert section(s,start,end)==section(old,start,end)
    for filename,body in [('product',s),('plugin64',plugin)]:compile(body,'spanver/'+filename+'.py','exec',dont_inherit=True,optimize=0)
    return s.encode('utf8'),plugin.encode('utf8')
