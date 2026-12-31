"""Technical L33/34/35. Specialize only the registered algorithms, keeping P6 layout."""
from pathlib import Path
import ast,sys,textwrap
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from project33 import *
import patterns
DEPS={'project33.py':'77ed59506e9209896567da513f8e4100e91190677a7fbba0c8ad7a90c2ba760f',
      'patterns.py':'171666ed86c389ea658be1c360a32a172fe09a79cb2c8cc3bd8bb56ad182afcd',
      'switch33.py':'ac5c26a18ffc05565e69d7fbf0c68f98519ad68da39629bfc174fb24cef94f42'}
def require():
    check()
    assert all(b.shafile(HERE/k)==v for k,v in DEPS.items())
def edits(source,plugin,where,mapping):
    if where not in ('plugin','product'):raise ValueError('Unknown F29 placement')
    original=b.read(EDITS).decode('utf8')
    expanded=patterns.convert_f29(original,mapping)
    factory='\n@lru_cache(maxsize=1)\ndef _adjust_factory64():\n'+textwrap.indent(expanded,'    ')+'\n    return adjust64\n\n'
    fn=ast.parse(factory).body[0]
    assert ast.dump(ast.Module(body=fn.body[:-1],type_ignores=[]))==ast.dump(ast.parse(expanded))
    anchor='def _run_plugin64(a, d, cfg):'
    if where=='product':source=one(source,anchor,factory+anchor)
    else:plugin+='\nfrom functools import lru_cache\nfrom .product import _rt64_compile,_L64\n'+factory
    trigger='    events = tuple(events)\n    totals = [0.0] * 5'
    condition="    if intervals and ('не' in a or _DEC.search(a)):\n"
    if where=='plugin':condition+='        from .plugin64 import _adjust_factory64\n'
    assert "_DEC = _rt64_compile(" in source
    source=one(source,trigger,'    events = tuple(events)\n'+condition+
      '        intervals, events = _adjust_factory64()(d, a, intervals, events)\n    totals = [0.0] * 5')
    return source,plugin
GATE="""initial = gate >= 0.7
off = tuple(agree((),m,events,2))
"""
ALGORITHM="""if m[2] or (m[1] and m[3]):return (gate,off)
marks = blend(local,loc,0.25)
raw = ent._lib_ground.offsets(bounds,ent._lib_reach.options(bounds,marks,0.3,m)[3])
ae = tuple(agree(raw,m,events,2))
if not ae:return (gate,())
base = _new64((state,margin,x),model,ae,_whole(state))
"""
DECIDE={'L33':"""if not sem_apply(off,context[2]) and sem_apply(base,context[2]):
    from .plugin64 import switch33
    active=switch33(a,pair[0]['coords'],gate,base,model,context,clean_document)
    if not active:return (gate,())
    if not initial:return (gate,ae)
""",'L34':"""if not sem_apply(off,context[2]) and sem_apply(base,context[2]):
    from .plugin64 import switch34
    if not switch34(a,pair[0]['coords'],gate,base,model,context,clean_document):return (gate,off)
""",'L35':''}
SKIP={'L33':"""if not initial and sem_apply(off,context[2]):return (gate,())
""",'L34':"""if not initial:return (gate,off)
""",'L35':"""if not initial:return (gate,())
"""}
def adapt(src,plugin,mode):
    src,plugin=previous.add_xx(src,plugin)
    plugin=one(plugin,'Public XX interface.','Public '+NAME[mode]+' interface.')
    plugin=one(plugin,'_decision(profile(a,pair,state,base,model,context),model["recipe"])',
                '_decision(profile(a,pair,state,base,model,context),(2,1,1,0,1,1,2))')
    if mode=='L34':
        plugin=one(plugin,'rank,heads=model["locator"][1]','rank,head=model["xx"]')
        plugin=one(plugin,'scores=logits(rec,rank,heads[1])','scores=logits(rec,rank,head)')
    if mode in ('L33','L34'):
        code=b.read(HERE/'switch33.py').decode('utf8')
        code=code[code.index('import math,re'):]
        if mode=='L33':
            code=one(code,section(code,'def _take34(','def switch33('),'')
            code=code[:code.index('def switch34(')]
        else:
            code=one(code,section(code,'def _take33(','def _take34('),'')
            code=one(code,section(code,'def switch33(','def switch34('),'')
        plugin+='\n'+code.rstrip()+'\n'
    start='            active = gate >= 0.7\n'
    end='            if len(base) == 1 and not m[1] and not m[2]:\n'
    src=one(src,section(src,start,end),textwrap.indent(GATE+SKIP[mode]+ALGORITHM+DECIDE[mode],' '*12))
    src=one(src,'            context = [doc, None]\n','            context = [doc, None, op, None]\n')
    src=one(src,'if tuple(model[\'recipe\']) != (2, 1, 1, 0, 1, 1, 2):',
              'if tuple(model[\'recipe\']) != '+repr(tuple(RECIPE[mode]))+':')
    src=one(src,'Expected XX-1208 recipe','Expected '+NAME[mode]+' recipe')
    if mode!='L34':
        src=one(src,'                if complete and events:\n','                if complete and events and not forced:\n')
        src=one(src,'            if m[2] or (m[1] and m[3]):\n                ch =','            if m[2]:\n                ch =')
    return src,plugin
def transform(product,bridge,oldmeta,name,envelope,where,mode,packed,table):
    old=product.decode('utf8')
    s=patterns.apply(old,packed)
    plugin=bridge.decode('utf8')
    for key,tag,v in [('NAME','name',name),('NUMERIC_SHA','model_json',envelope['model_json']),
                      ('MODEL_SHA','model_packed',envelope['model_packed'])]:
        prefix=key+' = '
        s=one(s,prefix+repr(oldmeta[tag]),prefix+repr(v))
    s,plugin=adapt(s,plugin,mode)
    s,plugin=edits(s,plugin,where,table['added'])
    for start,end in [('def _long(','def _compact('),('def _compact(','def predict('),
                      ('def _stream(','def _short('),('def _describe(','    return result\n')]:
        assert section(s,start,end)==section(old,start,end)
    for filename,body in [('product',s),('plugin64',plugin)]:compile(body,'spanver/'+filename+'.py','exec',dont_inherit=True,optimize=0)
    return s.encode('utf8'),plugin.encode('utf8')
