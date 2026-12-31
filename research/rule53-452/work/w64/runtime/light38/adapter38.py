"""L38. XGJ-799 changes the gate, preserving the prior side, active heads, and F29."""
import sys,textwrap,ast
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from project38 import *
patterns=old.patterns
DEPS={'project38.py':'4ea56f54d60778a9e6289a64a511550fc135d1f6c19ada791c2d7f0dd3de3b00',
      'switch38.py':'18c0ba9ca4d334c601f6c74da0004740db0aa9b29b2e7613028e057bd14411e5',
      'geometry36.py':'61eeb50d127dc91f37496f5bb00a116658763324e6cbeec69b85d12fb1ecd126'}
def require():
    check()
    assert all(b.shafile(HERE/k)==v for k,v in DEPS.items())
def geometry(src,plugin):
    original=b.read(HERE/'geometry36.py').decode('utf8')
    method=section(original,'def _expected36(','def ratio(')
    ratio=original[original.index('def ratio('):]
    plugin=one(plugin,'    def _decision(profile,recipe):',textwrap.indent(method,'    ')+'\n    def _decision(profile,recipe):')
    plugin=one(plugin,'        matrix=_risk_matrix(rec,spans)\n','')
    plugin=one(plugin,'profile[2][1,1,0]=_expected(scores,whole,BROAD[0],matrix)',
      'profile[2][1,1,0]=_expected36(scores,whole,BROAD[0],rec,spans,lambda:_expected(scores,whole,BROAD[0],_risk_matrix(rec,spans)))')
    size='        '
    before=section(src,size+'def ratio(lm, pair):',size+'def blend(a, b, w):')
    src=one(src,before,textwrap.indent(ratio,size)+'\n')
    # The exact same distribution is used in every region. Verify its shape once.
    test='all((d >= c and math.isfinite(p) and (p >= 0) for ((c, d), p) in dist))'
    src=one(src,'        def _expect(item, dist, width):','        def _expect(item, dist, width, proper=None):')
    src=one(src,'or (not '+test+'):', 'or (not ('+test+' if proper is None else proper)):')
    src=one(src,'profiles[adaptive] = [_expect(t, dist, width) for t in regions]',
              'proper = '+test+'\n'+' '*20+'profiles[adaptive] = [_expect(t, dist, width, proper) for t in regions]')
    return src,plugin
def transform(product,bridge,oldmeta,name,envelope,where,mode,packed,table):
    assert mode=='L38'
    oldsrc=product.decode('utf8')
    src=patterns.apply(oldsrc,packed)
    for key,tag,v in [('NAME','name',name),('NUMERIC_SHA','model_json',envelope['model_json']),
                      ('MODEL_SHA','model_packed',envelope['model_packed'])]:
        prefix=key+' = '
        src=one(src,prefix+repr(oldmeta[tag]),prefix+repr(v))
    src,plugin=old.adapt(src,bridge.decode('utf8'),'L33')
    src=one(src,'Expected XGD-523 recipe','Expected XGJ-799 recipe')
    src=one(src,"if tuple(model['recipe']) != "+repr(tuple(old.RECIPE['L33']))+':',
               "if tuple(model['recipe']) != "+repr(tuple(RECIPE[mode]))+':')
    start='            initial = gate >= 0.7\n'
    end='            if len(base) == 1 and not m[1] and not m[2]:\n'
    branch="""initial = gate >= 0.7
off = tuple(agree((),m,events,2))
marks = blend(local,loc,0.25)
raw = ent._lib_ground.offsets(bounds,ent._lib_reach.options(bounds,marks,0.3,m)[3])
ae = tuple(agree(raw,m,events,2))
base = _new64((state,margin,x),model,ae,_whole(state)) if ae else ()
possible = not sem_apply(off,context[2]) and bool(sem_apply(base,context[2]))
from .plugin64 import switch38
if not switch38(a,pair,bounds,gate,base,possible,model,context,clean_document):return (gate,())
if not initial:return (gate,ae)
"""
    src=one(src,section(src,start,end),textwrap.indent(branch,' '*12))
    assert '_EARLY = False' in src
    plugin=one(plugin,'Public XGD-523 interface.','Public XGJ-799 interface.')
    core=b.read(HERE/'switch38.py').decode('utf8')
    core=core[core.index('import math,re'):]
    plugin=plugin[:plugin.index('from collections import Counter\nfrom operator import itemgetter')-len('import math,re\n')]+core
    assert 'from collections import Counter,defaultdict' in plugin and '_take33' not in plugin
    src,plugin=geometry(src,plugin)
    src,plugin=old.edits(src,plugin,where,table['added'])
    for start,end in [('def _long(','def _compact('),('def _compact(','def predict('),
                      ('def _stream(','def _short('),('def _describe(','    return result\n')]:
        assert section(src,start,end)==section(oldsrc,start,end)
    for filename,body in [('product',src),('plugin64',plugin)]:
        compile(body,'spanver/'+filename+'.py','exec',dont_inherit=True,optimize=0)
    return src.encode('utf8'),plugin.encode('utf8')
