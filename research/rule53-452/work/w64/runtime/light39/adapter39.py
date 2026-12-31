"""L39. XGI-4215 uses the original XZ prior and checks source alignment after localization."""
import sys,textwrap,ast
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from project39 import *
from struct39 import structural
patterns=old.patterns
DEPS={'project39.py':'d6355a940e14e4f81c7792110cde1b388bafd26b5646d422694fb771816a05b1',
      'switch39.py':'c144846ee3bc98fd1ba92a264546ee3fc95039d46fa6efa67116110962e50aca',
      'struct39.py':'89fb7e11225df504321533f095e5726490327ef9d427c18865cb43598eb8598e',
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
    assert mode=='L39'
    oldsrc=product.decode('utf8')
    src=patterns.apply(oldsrc,packed)
    for key,tag,v in [('NAME','name',name),('NUMERIC_SHA','model_json',envelope['model_json']),
                      ('MODEL_SHA','model_packed',envelope['model_packed'])]:
        prefix=key+' = '
        src=one(src,prefix+repr(oldmeta[tag]),prefix+repr(v))
    src,plugin=old.adapt(src,bridge.decode('utf8'),'L33')
    src=one(src,'Expected XGD-523 recipe','Expected XGI-4215 recipe')
    src=one(src,"if tuple(model['recipe']) != "+repr(tuple(old.RECIPE['L33']))+':',
               "if tuple(model['recipe']) != "+repr(tuple(RECIPE[mode]))+':')
    start='            initial = gate >= 0.7\n'
    end='            if len(base) == 1 and not m[1] and not m[2]:\n'
    branch="""initial = gate >= 0.7
if not initial:return (gate,())
off = tuple(agree((),m,events,2))
marks = blend(local,loc,0.25)
raw = ent._lib_ground.offsets(bounds,ent._lib_reach.options(bounds,marks,0.3,m)[3])
ae = tuple(agree(raw,m,events,2))
if not ae:return (gate,())
base = _new64((state,margin,x),model,ae,_whole(state))
if not sem_apply(off,context[2]) and sem_apply(base,context[2]):
    from .plugin64 import switch39
    if not switch39(a,pair[0]['coords'],gate,base,model,context,clean_document):return (gate,())
"""
    src=one(src,'_xx64().predict(a, pair, state, base, model, context)','_xx64().screen39(a, pair, state, base, model, context, margin, gate)')
    src=one(src,section(src,start,end),textwrap.indent(branch,' '*12))
    assert '_EARLY = False' in src
    plugin=one(plugin,'Public XGD-523 interface.','Public XGI-4215 interface.')
    core=b.read(HERE/'switch39.py').decode('utf8')
    core=core[core.index('import math,re'):]
    plugin=plugin[:plugin.index('from collections import Counter\nfrom operator import itemgetter')-len('import math,re\n')]+core
    assert 'from collections import Counter,defaultdict' in plugin and '_take33' not in plugin
    src,plugin=geometry(src,plugin)
    plugin=structural(plugin,one,section,b.read(CORE[mode]/'cuts64.py').decode('utf8'),
                       b.read(TRANSFER/'xgi4215.py').decode('utf8'))
    src,plugin=old.edits(src,plugin,where,table['added'])
    for start,end in [('def _long(','def _compact('),('def _compact(','def predict('),
                      ('def _stream(','def _short('),('def _describe(','    return result\n')]:
        assert section(src,start,end)==section(oldsrc,start,end)
    for filename,body in [('product',src),('plugin64',plugin)]:
        compile(body,'spanver/'+filename+'.py','exec',dont_inherit=True,optimize=0)
    return src.encode('utf8'),plugin.encode('utf8')
