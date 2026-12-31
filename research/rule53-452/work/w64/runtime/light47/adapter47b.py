"""L47 static textual patch. Preserve F41 and replay only the selected additional gate."""
import ast,sys,textwrap
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from project47b import *
import spaces47
DEPS={'project47b.py':'c3e0c0a22793aa94bf89e046df40896cf08dfe5a88cafdaf45305d78dc1f52fd','spaces47.py':'6d55c48e6a2b33c4247a54944bbad5901856a511ed0a951790d1a90deac60168'}
BRANCH="""if not ae or (not possible and gate+.08<.70):return (gate,())
if possible or not (gate-.08>=.70):
    from .plugin64 import switch38
    if not switch38(a,pair,bounds,gate,base,possible,model,context,clean_document):return (gate,())
single=len(base)==1 and not m[1] and not m[2]
eligible=single and possible and context[2][0] not in ('clear','add')
if not initial and (not eligible or len(ae)!=1):return (gate,ae)
if not single:return (gate,base)
original=_xx64().predict(a,pair,state,base,model,context)
old=original if initial else ae
if eligible and len(original)==1:
    from .plugin64 import drop196
    if drop196(pair,original,gate,model,ratio,ent._lib_ground.channels,material):return (gate,())
return (gate,old)
"""
EXTRA="""def signals196(pair,model,ratio,channels,material=None):
    lm=pair[0]['lm']
    theta=model['theta']
    cond=model['conditional']
    xs,fs=(ratio(lm,cond),channels(lm,theta)) if material is None else material
    cut=[(*t[:3],0,0,*t[5:8],0,0,t[10]) for t in lm]
    def clamp(x):return min(12.,max(-12.,x))
    return tuple(tuple(map(clamp,(x,y,x-y,1.-f[4],f[3]-r[3],.5*int(bool(a[6]))+.5*int(bool(a[7])))))
        for a,x,y,f,r in zip(lm,xs,ratio(cut,cond),fs,channels(cut,theta),strict=True))
def margin196(g):return min(.90,max(-.90,3.2*(g-.7)))
def features196(pair,span,g,raw):
    b,words=pair
    n=len(raw)
    imp=[i for i,w in enumerate(words) if w[3] or w[4] or w[5]]
    inside=[i for i,(l,r) in enumerate(b['coords']) if any(p<=l<=q or p<=r<=q for p,q in span)]
    avg=_mean33
    x=[1.,margin196(g),len(inside)/n,avg([not a[5] for a in b['lm']])]
    k=max(1,n//3)
    for xs in zip(*raw,strict=True):
        near=[avg(xs[max(0,i-2):i+3]) for i in range(n)]
        chunks=[avg(xs[l:h]) for l,h,*_ in b['bounds']]
        center=avg(xs)
        x.extend((center,avg([xs[i] for i in imp]),max(near),avg(xs[:k]),avg(xs[-k:]),
            avg([xs[i] for i in inside])-center,max(chunks)-min(chunks)))
    return tuple(int(round(4096.*t)) for t in x)
def score196(x,head):
    means,scale,weights=head
    return round(math.fsum(min(3.,max(-3.,(t/4096.-u)*r))*w for t,u,r,w in zip(x,means,scale,weights,strict=True)),10)
def below196(g,u):
    return round(abs(margin196(g))+.75*u,10)<-.14
def drop196(pair,original,g,model,ratio,channels,material=None):
    raw=signals196(pair,model,ratio,channels,material)
    return below196(g,score196(features196(pair,original,g,raw),model['gate196']))
"""
VALIDATE="""if tuple(model['recipe']) != (0,0,1,0,1,1,2,0):
    raise ValueError('Expected XGP-196 recipe')
h=model.get('gate196')
if type(h) is not list or len(h)!=3 or any(type(row) is not list or len(row)!=46 or not all(type(v) is float and math.isfinite(v) for v in row) for row in h) or min(h[1])<=0:
    raise ValueError('Expected gate196')
"""
def bridge(src):
    src=one(src,'Public XGJ-799 interface.','Public XGP-196 interface.')
    return src+'\n'+EXTRA
def retain(text):
    # Internal context, per pair. Original tuple _state64 returns is unchanged.
    for start,end in (
        ('def _state64(a, pair, events, model):','def _state64(a, pair, events, model, saved=None):'),
        ('def _select64(a, state, x, margin, model, context, pair):','def _select64(a, state, x, margin, model, context, pair, material=None):'),
        ("            score = ratio(lm, model['conditional'])\n","            score = ratio(lm, model['conditional'])\n            if saved is not None:saved.append((score,ch))\n"),
        ('            (state, margin, ch, style_info) = _state64(a, pair, events, model)\n','            saved=[]\n            (state, margin, ch, style_info) = _state64(a, pair, events, model, saved)\n'),
        ('            (gate, out) = _select64(a, state, x, margin, model, context, pair)\n',
         '            (gate, out) = _select64(a, state, x, margin, model, context, pair, saved[0])\n')):
        text=one(text,start,end)
    return text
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
    text=retain(text)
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
        if key=='spanver/product.py':
            reduced[key]=source
            audit[key]=dict(source=b.sha(source),result=b.sha(source),reason='preserved by plan',applied=False,removed=0)
        else:
            reduced[key],audit[key]=spaces47.compact(source,key)
        assert spaces47.recover(reduced[key],audit[key])==source
    return reduced,audit
