"""Specialize exactly the registered XM recipe. No example texts or prior predictions."""
from pathlib import Path
import sys,json,math,textwrap,ast,re,importlib.util
HOME=Path(__file__).resolve().parent
sys.path.insert(0,str(HOME))
from bundle64 import sha,shafile,wrapper,read,json_bytes
from codec64 import exact_json
from compute64 import exact
import merged64,logic64,fusion64,special64,logicadapter64
PLAN='8ab2ad8f934df48cd689eb114cac05bd37facc38dbb7a48478efd09e45757396'
WEIGHTS='929dde72905a87abc09f65ae11f95ed29c589a5ff237f69c124da7ed077fdae7'
SOURCES={
'xm64.py':'1d070124297f760457dcdb43ba091dafa55bd62439791dcc3e823903731b850c',
'cost64.py':'d19441c78c6d23c0e061271f53bfcb316df704b7ad6cc09c17bf9b4d06ab3b28',
'dual64.py':'c376d4da8f78875ded3b9834613e3cc31bf631b2f280258872cce3d4bc5e4175',
'proof64.py':'824db043f64c50e2279589048603d261c490cfdf6fd653404c9fb3ac26cd206e',
'sem64.py':'561e6d5dffc3c0f56bbad70c8adca43ae469f6a8f2c0e99e4089d809afb2a24b'}
LINK=sha(exact_json(SOURCES))
RECIPE=[12,.70,7]
def require():
    assert shafile(HOME/'plan-xm.md')==PLAN
    assert shafile(HOME/'logicadapter64.py')=='16dc507f82ee7779b0b45b84b57a63c89d4713341aaf801c10967b3b1d78bcc5'
    merged64.require()
def example():
    require()
    root=HOME.parent/'xm'
    base=root/'transport/spanver'
    files={n:read(base/n) for n in SOURCES}
    assert all(sha(b)==SOURCES[n] for n,b in files.items())
    assert shafile(base/'entry63.py')==wrapper.E2_SOURCE
    files['plugin64.py']=b'from .xm64 import infer64\n'
    content=read(root/'models/XM-3127.json')
    assert sha(content)==WEIGHTS
    model=json.loads(content)
    assert model['recipe']==RECIPE and content==exact_json(model)
    return files,model
def check(model):
    if model.get('recipe')!=RECIPE:raise ValueError('This version requires XM [12,.70,7]')
    if set(model)!=set(('theta','conditional','recipe','whole','heads','hist')) or set(model['heads'])!=set('EHR'):
        raise ValueError('All trained XM heads are required')
    def floats(xs):return all(type(v) in (int,float) and math.isfinite(v) for v in xs)
    if len(model['conditional'])!=2 or not all(len(row)==10 and floats(row) for row in (model['theta'],*model['conditional'])):
        raise ValueError('Three arrays of ten parameters are required')
    for head in (model['whole'],*model['heads'].values()):
        if tuple(map(len,head))!=(103,103,104) or not all(floats(row) for row in head):raise ValueError('XM head layout')
    hist=model['hist']
    if hist and not (all(type(l) is int and type(h) is int and 0<=l<h<=12 and p>=0 and math.isfinite(p)
                    for l,h,p in hist) and math.fsum(row[2] for row in hist)>0):
        raise ValueError('Invalid XM support distribution')
    return model,dict(full=sha(exact_json(model)),active=sha(exact_json(model)),
        retained={k:sha(exact_json(v)) for k,v in model.items()},omitted={},recipe=model['recipe'])

def segment(s,start,end):
    i=s.index(start)
    return s[i:s.index(end,i)]
def read_source(sources):
    for n,h in SOURCES.items():
        if sha(sources['spanver/'+n])!=h:raise ValueError('XM source was changed: '+n)
    return tuple(sources['spanver/'+n].decode('utf8') for n in SOURCES)
def header(sources):
    xm=read_source(sources)[0]
    node=ast.parse(segment(xm,'HEADER =','BULLET =')).body[0]
    return ast.literal_eval(node.value.args[0])
def semantic(raw):
    assert sha(raw)==SOURCES['sem64.py']
    src=raw.decode('utf8')
    i=src.index('def _evaluate(doc,answer):')
    j=src.index('    positives=negatives=bits=0',i)
    a=special64.SHORT.index('        a=_parse(row,cache)')
    b=special64.SHORT.index('def inspect64(',a)
    reduced=src[:i]+src[i:j].replace('return _MISS','return _NO')+special64.SHORT[:a]+merged64.DELAY+'\n'+special64.SHORT[b:]
    source,signatures=fold(reduced,raw)
    compile(source,'sem64.py','exec')
    return source.encode('utf8'),signatures
TABLES=('_ROOTS','_MOD','_GUARD','_ORDER','_UNITS','_MULT','_MONTH','_CARD','_BOUND')
def immutable(v):
    if type(v) in (list,tuple):return tuple(immutable(x) for x in v)
    if type(v) not in (str,float,int,bool,type(None)):raise ValueError(type(v))
    return v
def fold(source,raw):
    loc=HOME.parent/'xm/transport/spanver/sem64.py'
    assert shafile(loc)==sha(raw)==fusion64.SOURCES['sem64.py']
    spec=importlib.util.spec_from_file_location('_static_semantics_tables',loc)
    module=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    values={}
    signatures={}
    for key in TABLES:
        obj=getattr(module,key)
        assert type(obj) is dict and all(type(k) is str for k in obj)
        rows=tuple((k,immutable(v)) for k,v in obj.items())
        assert json_bytes(obj)==json_bytes(dict(rows))
        values[key]=rows
        signatures[key]=sha(json_bytes(rows))
    tree=ast.parse(source)
    keep=[]
    for node in tree.body:
        if isinstance(node,ast.FunctionDef) and node.name in ('_family','_put','_units'):continue
        if isinstance(node,ast.For):
            if not isinstance(node.target,ast.Name) or node.target.id!='_table':raise ValueError('Unexpected setup loop')
            continue
        if isinstance(node,ast.Expr) and isinstance(node.value,ast.Call):
            if ast.unparse(node.value.func) not in ('_family','_put','_units','_CARD.update'):raise ValueError('Unexpected setup call')
            continue
        if isinstance(node,ast.Assign) and len(node.targets)==1 and isinstance(node.targets[0],ast.Name):
            k=node.targets[0].id
            if k in values:
                node.value=ast.parse('dict('+repr(values[k])+')',mode='eval').body
        keep.append(node)
    tree.body=keep
    ast.fix_missing_locations(tree)
    return ast.unparse(tree)+'\n',signatures


EXPECT=r'''def _expect(item,dist,width):
    a,b=item
    if b<a or not width or not all(d>=c and math.isfinite(p) and p>=0 for (c,d),p in dist):
        return _reference_expect(item,dist,width)
    mark=[]
    dice=[]
    hit50=[]
    size=(b-a+1)/width
    for (c,d),p in dist:
        hit=min(b,d)-max(a,c)+1
        if hit<=0:continue
        if 2*hit>=max(b,d)-min(a,c)+1:mark.append(p)
        dice.append(p*(2.*hit/(b+1-a+d+1-c)))
        if 2*hit>=d-c+1:hit50.append(p)
    return math.fsum(mark),math.fsum(dice),math.fsum(hit50),math.fsum(p*size for _,p in dist)
'''

PRED=r'''
def _select64(a,state,x,margin,model):
    ent,_,agree=_bindings64()
    bounds,m,local,loc,events=state
    changes={k:_logit(x,model['heads'][k]) for k in ('E','H','R')}
    gate=margin+1.*_delta('mean',changes)
    active=gate>=.70
    raw=()
    if active:
        marks=blend(local,loc,.25)
        raw=ent._lib_ground.offsets(bounds,ent._lib_reach.options(bounds,marks,.3,m)[3])
    out=tuple(agree(raw,m,events,2))
    if not active or not out:return gate,out
    whole=_whole(state)
    sample=(state,margin,x)
    return gate,_choose(sample,model,out,whole,((True,.5,1.,.2,.2),))[0]

def part64(a,pair,events,model,fast=False):
    state,margin,ch,style_info=_state64(a,pair,events,model)
    if fast and _EARLY and margin+.16<.70:
        _,_,agree=_bindings64()
        return state,margin,ch,None,None,tuple(agree((),state[1],events,2))
    x=_features(a,pair[0],pair[1],state,ch,margin,style_info)
    gate,out=_select64(a,state,x,margin,model)
    return state,margin,ch,x,gate,out

def effective64(a,pair,events,model):
    ent,_,_= _bindings64()
    b,words=pair
    m=ent._lib_resolve.data(events,b['bounds'])
    if m[2] or m[1] and m[3]:
        ch=ent._lib_ground.channels(b['lm'],model['theta'])
        return 'forced',ent._lib_resolve.harmonize((),m,0),ch
    state,margin,ch,x,gate,out=part64(a,pair,events,model,True)
    return 'bound' if x is None else 'active' if gate>=.70 else 'inactive',out,ch
'''
def linked(sources,mode):
    if mode not in ('U1','U2','U3'):raise ValueError(mode)
    xm,cost,dual,proof,sem=read_source(sources)
    body=proof[:proof.index('VARIANTS=')]+segment(proof,'def agree','def decide')
    body=exact(body,'from . import dual64 as du\n','')
    assert not 'du.' in body
    body=merged64.optimize(body)
    code='import math,re\nfrom functools import lru_cache\nfrom .sem64 import inspect64\n'
    code+=segment(xm,'HEADER =','FACTORS =')+segment(xm,'def clean_document','def prep64')
    code+='@lru_cache(maxsize=1)\ndef _bindings64():\n    from . import entry63 as ent\n'
    code+=textwrap.indent(body,'    ')+'\n    return ent,statements,agree\n'
    code+=segment(dual,'def logprob','def statistic')+segment(dual,'def blend','def decide')
    code+=segment(cost,'def scal','def inputs')
    features=segment(xm,'def sem_apply','def sample64')
    features=exact(features,'def _features(a,b,words,state,ch,r):','def _features(a,b,words,state,ch,r,style_info):')
    features=exact(features,'bounds,m,rates,local,laws,events,scale,extra=state','bounds,m,local,laws,events=state')
    features=exact(features,'style.style(fragment)[:10]','style_info[:10]')
    code+=features+segment(xm,'def _logit','def gate64')
    actions=segment(xm,'def _project','def actions64')
    actions=exact(actions,'bounds,_,_,raw,laws,*_=state','bounds,_,raw,laws,_=state')
    actions=exact(actions,'dual.blend(raw,laws[0],.25)','blend(raw,laws,.25)')
    assert actions.count('bounds,m,_,_,_,events,*_=state')==2
    actions=actions.replace('bounds,m,_,_,_,events,*_=state','bounds,m,_,_,events=state')
    actions=actions.replace('proof.agree(','_bindings64()[2](')
    if mode!='U1':
        actions=exact(actions,'def _expect(item,dist,width):','def _reference_expect(item,dist,width):')
        actions+='\n'+EXPECT+'\n'
    code+=actions
    route=logic64.bind(logicadapter64.SPECIAL,logicadapter64.INFER,'N3')
    state=segment(route,'def _score64','    raw=()')
    state=exact(state,'def part64(a,pair,events,model):','def _state64(a,pair,events,model):')
    state=exact(state,'    explanation,listing,h=ent._lib_residual.style(a[bounds[0][2]:bounds[-1][3]+1])[:3]',
      '    style_info=ent._lib_residual.style(a[bounds[0][2]:bounds[-1][3]+1])\n    explanation,listing,h=style_info[:3]')
    state+='    loc=tuple(_score64(score[l:r]) for l,r,*_ in bounds)\n    return (bounds,m,local,loc,events),margin,ch,style_info\n'
    code+=state+'\n_EARLY='+str(mode!='U1')+'\n'+PRED+'\n'
    decide=segment(route,'def decision64','def effective64')
    code+=exact(decide,'    op=inspect64(doc,answer)','    doc=clean_document(doc)\n    op=inspect64(doc,answer)')
    infer=route[route.index('from .product import token_rows64'):]
    infer=exact(infer,"tuple(model['recipe'])!=(0,0,.70,0)","tuple(model['recipe'])!=(12,.70,7)")
    code+=infer.replace('different XI recipe','different XM recipe')
    data,tables=semantic(sem.encode('utf8'))
    tree={'spanver/sem64.py':data,'spanver/plugin64.py':code.encode('utf8')}
    compile(code,'xm-specialized.py','exec')
    return tree,dict(sources={k:sha(b) for k,b in tree.items()},selective_formula=True,semantic_tables=tables,
        semantic_action_only=True,logic_plan=logic64.PLAN,merged_plan=merged64.PLAN,xm_plan=PLAN,allowed_recipe=RECIPE,
        clipped_bound=mode!='U1',option=[True,.5,1.,.2,.2])
