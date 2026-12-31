"""Exact placement of the frozen XGI-4215 retained features in the XX factory."""
import textwrap,ast
def structural(plugin,one,section,reference,actions):
    # Keep the source alignment operations in an independent scope with a shared
    # immutable set of definitions. The document support is local to one request.
    code=section(reference,'CLOSE=re.compile','def observe(')
    cut="""
from functools import lru_cache
@lru_cache(maxsize=1)
def _cuts39():
"""+textwrap.indent(code,'    ')+"""
    return _NS(source=source,units=units,key=key,evidence=evidence,path=path)
"""
    exact=ast.parse(code)
    placed=ast.parse(cut).body[-1]
    assert ast.dump(exact)==ast.dump(ast.Module(body=placed.body[:-1],type_ignores=[]))
    helpers=section(actions,'def _features(','def _run(')
    helpers=one(helpers,'    parts=cuts.units(b);masks=[]','    cuts=_cuts39()\n    parts=cuts.units(b);masks=[]')
    helpers=one(helpers,'    avg=xx._average','    avg=_average')
    helpers=one(helpers,'root=z.width(coords,h)','root=width39(coords,h)')
    method="""
def screen39(a,pair,state,base,model,context,margin,gate):
    saved=[]
    h=_decision(profile(a,pair,state,base,model,context,saved),(2,1,1,0,1,1,2))
    if len(h)!=1 or context[2][0] in ('add','clear') or state[1][1] or state[1][2]:return h
    if len(context)==4:context.append(None)
    if context[4] is None:context[4]=_cuts39().source(clean_document(context[0]))
    if saved:
        rec=saved[0]
    else:
        if context[1] is None:context[1]=_support(clean_document(context[0]))
        rec=(pair[0]['coords'],contrasts(pair[1],context[1]))
    w=width39(rec[0],base)
    return h if _keep(pair,context[4],rec,(state,margin),h,gate,w,model['keep']) else ()
"""
    plugin=one(plugin,'rank,heads=model["locator"][1]','rank,head=model["xx"]')
    plugin=one(plugin,'scores=logits(rec,rank,heads[1])','scores=logits(rec,rank,head)')
    plugin=one(plugin,'def profile(a,pair,state,base,model,context):',
                      'def profile(a,pair,state,base,model,context,saved=None):')
    plugin=one(plugin,'        whole=[row[0] for row in shapes]',
                      '        if saved is not None:saved.append(rec)\n        whole=[row[0] for row in shapes]')
    before='    return _NS(support=_support,record=record,profile=profile,decision=_decision,predict=predict)'
    after=before[:-1]+',screen39=screen39,features39=_features,keep39=_keep,cuts39=_cuts39)'
    plugin=one(plugin,before,textwrap.indent(cut+helpers+method,'    ')+after)
    return plugin
