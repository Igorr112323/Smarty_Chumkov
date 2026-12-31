"""L44 static textual patch. Preserve F41 and replay only the selected additional gate."""
import ast,sys,textwrap
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from project44 import *
import spaces44
DEPS={'project44.py':'060885221dcfc278347f580f21c62eef90f7c47d74995cb9acc1a99f68cf2b51','spaces44.py':'6d55c48e6a2b33c4247a54944bbad5901856a511ed0a951790d1a90deac60168'}
BRANCH="""if ae and (possible or not (gate+.08<.70)):
    keep=True
    if possible or not (gate-.08>=.70):
        from .plugin64 import switch38
        keep=switch38(a,pair,bounds,gate,base,possible,model,context,clean_document)
    if keep:
        if not initial:return (gate,ae)
        if len(base) == 1 and not m[1] and not m[2]:
            return (gate, _xx64().predict(a, pair, state, base, model, context))
        if base:return (gate,base)
if m[1] or m[2] or len(base)>1 or context[2][0] in ('clear','add'):return (gate,())
return (gate,_xx64().recover81(a,pair,state,base,model,context,gate,margin))
"""
RECOVER="""def recover81(a,pair,state,base,model,context,g,r):
    coords=pair[0]['coords']
    if context[1] is None:context[1]=_support(clean_document(context[0]))
    raw=contrasts(pair[1],context[1])
    h=_decision(profile(a,pair,state,base,model,context,raw),(2,1,1,0,1,1,2)) if base else ()
    w=sum(any(l<=x<=y or l<=z<=y for l,y in base) for x,z in coords)/len(coords)
    return gate81(a,pair,(state,r),(coords,raw),context[2],g,w,base,h,(),model['gate81'])
"""
VALIDATE="""if tuple(model['recipe']) != (0,0,0,1,2,0,0):
    raise ValueError('Expected XGN-81 recipe')
h=model.get('gate81')
if type(h) is not list or len(h)!=3 or any(type(row) is not list or len(row)!=44 or not all(type(v) is float and math.isfinite(v) for v in row) for row in h) or min(h[1])<=0:
    raise ValueError('Expected gate81')
"""
def extra():
    text=b.read(P81/'xgn81.py').decode()
    source=section(text,'_END=re.compile(', 'def _run(')
    source=one(source,'xm._round(v)','int(round(4096.*v))')
    source=one(source,'xm.proof.agree(item,state[1],state[5],2)','agree(item,state[1],state[4],2)')
    source=one(source,'def predict(x,head):','def score81(x,head):')
    source=one(source,'shift=predict(x,head)','shift=score81(x,head)')
    assert 'xm.' not in source and 'j.' not in source
    return textwrap.indent('avg=_average\n'+source+RECOVER,'    ')
def bridge(src):
    src=one(src,'Public XGJ-799 interface.','Public XGN-81 interface.')
    src=one(src,'def profile(a,pair,state,base,model,context):','def profile(a,pair,state,base,model,context,raw=None):')
    src=one(src,'rec=(b["coords"],contrasts(words,context[1]),intervals,shapes)',
              'rec=(b["coords"],contrasts(words,context[1]) if raw is None else raw,intervals,shapes)')
    marker='    return _NS(support=_support,record=record,profile=profile,decision=_decision,predict=predict)'
    result=marker[:-1]+',recover81=recover81,gate81=gate81,groups81=groups,features81=inputs81,propose81=fallback,score81=score81,allowed81=allowed)'
    return one(src,marker,extra()+result)
def factory(text):
    marker='@lru_cache(maxsize=1)\ndef _adjust_factory64():'
    raw=section(text,marker,'def _run_plugin64(')
    assert raw.count(marker)==1 and raw.endswith('    return adjust64\n\n')
    return raw
def adjusted(src,plugin,option):
    body=factory(src)
    if option=='product':
        return src,plugin
    if option!='plugin':raise ValueError('Unknown placement')
    invocation='        intervals, events = _adjust_factory64()(d, a, intervals, events)\n'
    alias='        from .plugin64 import _adjust_factory64\n'
    changed=one(one(src,body,''),invocation,alias+invocation)
    restored=one(one(changed,alias+invocation,invocation),'def _run_plugin64(a, d, cfg):',body+'def _run_plugin64(a, d, cfg):')
    assert restored==src
    return changed,plugin+'\nfrom functools import lru_cache\nfrom .product import _rt64_compile,_L64\n'+body
def sources(program,prior_plugin,original,changes,where):
    text=program.decode('utf8')
    assert b.sha(program)==original['product'] and b.sha(prior_plugin)==original['plugin']['spanver/plugin64.py']
    for k,v in (('NAME','name'),('MODEL_SHA','model_packed'),('NUMERIC_SHA','model_json')):
        text=one(text,k+' = '+repr(original[v])+'\n',k+' = '+repr(changes[v])+'\n')
    first='            if not ae or (not possible and gate+.08<.70):'
    last='        def part64('
    prev=section(text,first,last)
    assert 'if len(base) == 1' in prev and 'switch38' in prev
    text=one(text,prev,textwrap.indent(BRANCH,' '*12)+'\n')
    begin="            if tuple(model['recipe']) != (1, 2, 1, 1, 2, 0):"
    end="            (blocks, op) = decision64(doc, answer, model)"
    text=one(text,section(text,begin,end),textwrap.indent(VALIDATE,' '*12))
    small=bridge(prior_plugin.decode('utf8'))
    previous=factory(program.decode('utf8'))
    assert factory(text)==previous
    text,small=adjusted(text,small,where)
    assert (text+small).count(previous)==1
    for name,content in (('product',text),('plugin64',small)):compile(content,'spanver/'+name+'.py','exec',dont_inherit=True,optimize=0)
    return {'spanver/product.py':text.encode('utf8'),'spanver/plugin64.py':small.encode('utf8')}
def transform(program,one_plugin,original,changes,where):
    full=sources(program,one_plugin,original,changes,where)
    reduced={};audit={}
    for key,source in full.items():
        reduced[key],audit[key]=spaces44.compact(source,key)
        assert spaces44.recover(reduced[key],audit[key])==source
    return reduced,audit
