"""Lossless technical patch over CPython source in the two frozen F29 templates."""
from pathlib import Path
import ast,sys,hashlib,textwrap,json
HERE=Path(__file__).resolve().parent
HOME=HERE.parent
W=HOME.parent
sys.path[:0]=[str(HERE),str(HOME/'light33'),str(HOME)]
from project33 import b,section,one,EDITS as F29_SRC,EDITS_SHA as F29,TEST_SHA as TEST29
import patterns
from codec64 import exact_json
F41_SRC=W/'edits41/adjust.py'
F41='d1913ae9688bd6f5f4821f284d190b312e282e9bac7aa7f269235d79969c62b8'
PLAN='ee5738bd44c0b5f038e657409a21bac856a6ed014d7c53b6308c70334c8d9427'
assert __debug__ and b.shafile(HERE/'plan.md')==PLAN
REFERENCE={
    'L41':('light38','L38','XGJ-799','d27fe4c092db51601f48ddc1f2de644d196ebb043ffaf40d0740721f796bde6c','97088f50b4c13561d8ab752f497c6daf0f6d71bf9c8b65ffa1513bba49822600','6557db8ad0f577cdf5012206c545bb727a2f21ccb764f4992c8e951de3fd4ae3'),
    'L42':('light39','L39','XGI-4215','50fe9703cf1ad9c74d0469f6a286488cd62af1256754fa9ac25d92c30d55392d','0c4d47ae515604a9cd1156fa6852ee4baff3a434dac903cef23eccc802177279','3bd3315b877e113b49c424edb075eaf30bd5bde74b9e6dc833df4ceaa5a851ea')}
NAME={m:v[2]for m,v in REFERENCE.items()}
ACTIVE_SHA={m:v[-1] for m,v in REFERENCE.items()}
RECIPE={'L41':[1,2,1,1,2,0],'L42':[1,3,2,2,2,2,2]}
AUTH={
    'adjust.py':F41,
    'plan.md':'6228e6b760a3284becb92d6deb83f60c78dc6ab294ffd11a5153d9848d31bb87',
    'edcheck2.py':'ea330ad655a8571f36acc9f7e672845e1cc12cd5131c556328fc12134cd45b58',
    'tested2.json':'cf094a40f2e13249e4898d08f599a395b1b7d0a57300823c3184f2fc57a10ee5',
    'all37-start.json':'76b940e7f662577f0c01080d5b02b0b3ecd16ea02298bc3e2a900bfb07cc7855',
    'all37-complete.json':'8ce21670be0717b818505c265117130d6f8a8ac38e78dccb3dd47e7793aa7ae4'}
def require():
    assert all(b.shafile(F41_SRC.with_name(n))==pin for n,pin in AUTH.items())
    assert b.shafile(HERE/'plan.md')==PLAN
    assert b.shafile(F29_SRC)==F29=='91f351b39d54bec021bf5778f09f353e7b286d099f48d39a767776ae1f66ea8c'
    assert b.shafile(F41_SRC)==F41
    assert b.shafile(HOME/'light33/patterns.py')=='171666ed86c389ea658be1c360a32a172fe09a79cb2c8cc3bd8bb56ad182afcd'
    assert b.shafile(F29_SRC.with_name('edcheck.py'))==TEST29
def parent(mode):
    import compactexe64 as exe
    lab,k,name,pin,receipt,active_sha=REFERENCE[mode]
    base=HOME/lab
    selected=json.loads(b.read(base/'first'/k/'selected.json'))
    root=base/selected['path']
    assert root==base/'first'/k/'product'/name/k/'standard'
    assert selected['sha256']==pin and selected['shell']['files_ok']==86 and selected['shell']['success']
    assert b.shafile(root/'receipt.json')==receipt and b.shafile(root/b.PACKED)==pin
    meta=exe.validate(root,pin)
    tech=meta[k.lower()]
    assert tech['placement']=='product' and tech['edits']==F29
    assert meta['reduction']['active']==active_sha and meta['reduction']['recipe']==RECIPE[mode]
    assert all(b.shafile(base/q)==h for q,h in tech['implementation'].items())
    assert tech['plan']==b.shafile(base/'plan.md')
    return root,meta
def active(mode):
    import release_archive64 as audit,zlib
    root,meta=parent(mode)
    data=audit.files_from(b.read(root/b.PACKED))[0]
    config=json.loads(zlib.decompress(data['spanver/model64.json.z']))
    model=config['model']
    assert b.sha(exact_json(model))==ACTIVE_SHA[mode]
    return model,meta['reduction']
def converted(mapped):
    orig=b.read(F29_SRC).decode('utf8')
    updated=b.read(F41_SRC).decode('utf8')
    assert b.sha(orig.encode('utf8'))==F29 and b.sha(updated.encode('utf8'))==F41
    pivot='def adjust64('
    new='def _many('
    assert orig.count(pivot)==updated.count(pivot)==updated.count(new)==1 and new not in orig
    assert orig[:orig.index(pivot)]==updated[:updated.index(new)]
    legacy=patterns.convert_f29(orig,mapped)
    fresh=legacy[:legacy.index(pivot)]+updated[updated.index(new):]
    assert orig[:orig.index(pivot)]+fresh[fresh.index(new):]==updated
    assert fresh[:fresh.index(new)]+orig[orig.index(pivot):]==legacy
    return legacy,fresh
def factory(code):
    wrapper='\n@lru_cache(maxsize=1)\ndef _adjust_factory64():\n'+textwrap.indent(code,'    ')+'\n    return adjust64\n\n'
    body=ast.parse(wrapper).body[0].body
    assert ast.dump(ast.Module(body=body[:-1],type_ignores=[]))==ast.dump(ast.parse(code))
    return wrapper
def transform(program,plugin,mapped,place):
    assert place in ('product','plugin')
    old=program.decode('utf8')
    bridge=plugin.decode('utf8')
    legacy,fresh=converted(mapped)
    initial=factory(legacy)
    final=factory(fresh)
    assert old.count(initial)==1
    call='        intervals, events = _adjust_factory64()(d, a, intervals, events)\n'
    assert old.count(call)==1
    if place=='product':
        src=one(old,initial,final)
        assert one(src,final,initial)==old
    else:
        alias='        from .plugin64 import _adjust_factory64\n'
        src=one(one(old,initial,''),call,alias+call)
        bridge+='\nfrom functools import lru_cache\nfrom .product import _rt64_compile,_L64\n'+final
        restored=one(one(src,alias+call,call),'def _run_plugin64(a, d, cfg):',initial+'def _run_plugin64(a, d, cfg):')
        assert restored==old
    for n,c in [('product',src),('plugin64',bridge)]:
        compile(c,'spanver/'+n+'.py','exec',dont_inherit=True,optimize=0)
    return src.encode('utf8'),bridge.encode('utf8')
