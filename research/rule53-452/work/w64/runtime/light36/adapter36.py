"""L36. Same active numerical layout as L33, one-way XZ-2901 deactivation, no forced off."""
import sys,textwrap,ast
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from project36 import *
patterns=old.patterns
DEPS={'project36.py':'7bab6c752b0cd31477b3db409deb3c3894953776d0d0cf50451903b17ae0ed8d',
      'switch36.py':'8d823366d4fe11ff907a32ec26b7a97cee32007d35e573c8faf124741c81f4d1',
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
    assert mode=='L36'
    oldsrc=product.decode('utf8')
    src=patterns.apply(oldsrc,packed)
    for key,tag,v in [('NAME','name',name),('NUMERIC_SHA','model_json',envelope['model_json']),
                      ('MODEL_SHA','model_packed',envelope['model_packed'])]:
        prefix=key+' = '
        src=one(src,prefix+repr(oldmeta[tag]),prefix+repr(v))
    src,plugin=old.adapt(src,bridge.decode('utf8'),'L33')
    src=one(src,'Expected XGD-523 recipe','Expected XGE-15 recipe')
    src=one(src,"if tuple(model['recipe']) != "+repr(tuple(old.RECIPE['L33']))+':',
               "if tuple(model['recipe']) != "+repr(tuple(RECIPE[mode]))+':')
    src=one(src,old.SKIP['L33'],old.SKIP['L35'])
    branch=old.DECIDE['L34'].replace('switch34','switch36').replace('(gate,off)','(gate,())')
    src=one(src,textwrap.indent(old.DECIDE['L33'],' '*12),textwrap.indent(branch,' '*12))
    plugin=one(plugin,'Public XGD-523 interface.','Public XGE-15 interface.')
    core=b.read(HERE/'switch36.py').decode('utf8')
    core=core[core.index('import math,re'):]
    core=one(core,section(core,'def _take33(','def _take34('),'')
    core=one(core,section(core,'def switch33(','def switch36('),'')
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
