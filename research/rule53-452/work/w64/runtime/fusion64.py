"""Generate one exact pass over shared XA/XC inputs for original XD. No expression depends on sample data."""
from pathlib import Path
import ast,hashlib,sys,json
HOME=Path(__file__).resolve().parent
sys.path.insert(0,str(HOME))
from bundle64 import sha,shafile,read,check,wrapper
PLAN='c4e3af9ac34349d30c57a7b0d4963f977f689a00c86975b1adae844ec2093edd'
NOTE='4d8076be8bbf3b0f004612c4d76b7cfb1c4d852ac2dfa78e1e779f406a3899b8'
SOURCES={'xa64.py':'587c444c81d2c16ce9b42fcc4c3cdae8a50199339625909cf7a644fe2e5c0381',
 'xc64.py':'654bf07c68b39c28d585641ace73f603d06457b144117e8423567950d505f5fa',
 'xs64.py':'2e1fd60d77c3b996a291eec29b100a718fe02e96f8e35802e44926faced8c633',
 'sem64.py':'561e6d5dffc3c0f56bbad70c8adca43ae469f6a8f2c0e99e4089d809afb2a24b',
 'xd64.py':'af5475f69b05a01da371cc6bbe4d14034000f6d8840d564a95e5c1cbd20b9b5f'}
WEIGHTS='8c93807521b2d57caa061f26cc349245c52d1bb0f985723daa2dcd2b45b5f544'
RECIPE=['M','M',4,2,9]
def require():
    check()
    assert shafile(HOME/'plan-xd.md')==PLAN and shafile(HOME/'correction-legacy.md')==NOTE
def example():
    require()
    root=HOME.parent/'xd'
    inputs={n:read(root/'transport/spanver'/n) for n in SOURCES}
    assert {n:sha(b) for n,b in inputs.items()}==SOURCES
    inputs['plugin64.py']=b'from .xd64 import infer64\n'
    raw=read(root/'models/XD-251.json')
    assert sha(raw)==WEIGHTS
    cfg=json.loads(raw)
    assert cfg['recipe']==RECIPE and set(cfg)=={'a','base','c','recipe','schema','theta'}
    return inputs,cfg

ACTION=r'''
    common=_q(global_vec)
    cache={}
    def proposals(conditional):
        actions,forced=_propose(answer,b,order if conditional else local)
        lst=[]
        for action in actions:
            item=cache.get(action)
            if item is None:
                x=_spanfeat(action,bounds,token,local,n,supports)
                spans=tuple((coords[l][0],coords[r-1][1]) for l,r in action)
                tokens=sum(r-l for l,r in action)
                item=(spans,tokens,_q(x)+common)
                cache[action]=item
            lst.append(item)
        return common,lst,prior,forced,n,ch
    return proposals,ch
'''

INFERENCE=r'''
from . import sem64
from . import xd64
from .product import token_rows64

def _xa64(rows,model):
    return tuple(region for get,_ in rows for region in _a_choose64(_a_scores(get(False),model),model['recipe']))

def _xc64(rows,model):
    delta,*recipe=model['recipe']
    heads=model['heads'][str(delta)]
    return tuple(region for get,_ in rows for region in _c_choose64(_c_scores(get(True),heads),recipe))

def _no_q64(answer,ap,cp):
    if not cp or ap==cp:return True
    common=xd64._vote(answer,(ap,cp),2)
    return bool(common and common==xd64._vote(answer,(ap,cp),1))

def _channels64(doc,answer,theta):
    return tuple(row[2] for row in token_rows64(answer,doc,theta))

def infer_channels64(doc,answer,model):
    theta=model['theta']
    if len(answer)>4096 or len(doc)>65536:
        return _reference(doc,answer,theta),(),_channels64(doc,answer,theta)
    op=sem64.inspect64(doc,answer)
    recipe=model['recipe']
    lazy=_LAZY and tuple(recipe)==('M','M',4,2,9)
    if lazy and op[0]=='clear':
        return (),(),_channels64(doc,answer,theta)
    rows=tuple(_joint_design64(answer,block,theta) for block in prepare64(doc,answer))
    vectors=tuple(row for _,channels0 in rows for row in channels0)
    cp=_xc64(rows,model['c'])
    if lazy and not cp:
        return xd64.finalize64((),op),(),vectors
    ap=_xa64(rows,model['a'])
    qp=() if lazy and _no_q64(answer,ap,cp) else _reference(doc,answer,theta)
    result=xd64.combine64(answer,(ap,cp,qp),op,recipe)
    return result,(),vectors

def infer64(doc,answer,model):
    return infer_channels64(doc,answer,model)[0]
'''
def _span(text,begin,end):
    left=text.index(begin)
    return text[left:text.index(end,left)]
def _names(source,prefix):
    for target in ('_scores','_best','choose64'):
        source=source.replace(target+'(',prefix+target.lstrip('_')+'(')
    return source
def linked(sources,lazy):
    """Validate exact structure and return the smaller dependency graph for the linked copy."""
    for name,h in SOURCES.items():
        if sha(sources['spanver/'+name])!=h:raise ValueError('Unrecognized code: '+name)
    def get(n):return sources['spanver/'+n+'.py'].decode('utf8')
    xa,xc,xs,xd=map(get,('xa64','xc64','xs64','xd64'))
    a,c=xa.splitlines(True),xc.splitlines(True)
    assert a[1:313]==c[1:313] and a[314:608]==c[314:608]
    assert a[313].startswith('MIX=') and c[313].startswith('BLENDS=')
    assert a[608].strip()=='actions,forced=_propose(answer,b,local)'
    assert c[608].strip()=='order=[]' and c[614].strip()=='actions,forced=_propose(answer,b,order)'
    assert _span(xa,'    lst=[]\n    for action in actions:','def _tree')==_span(xc,'    lst=[]\n    for action in actions:','def _tree')
    ta=_span(xa,'def _tree','def _logistic')
    assert ta==_span(xc,'def _tree','def direct64')
    common=''.join(a[:314]+[c[313]]+a[314:608]+c[608:614])
    common=common.replace('def design64(answer,entry,theta):','def _joint_design64(answer,entry,theta):')
    assert common.count('def _joint_design64')==1 and 'return tuple(round(x*4096.) for x in k)' in common
    a_head=_names(_span(xa,'def _logistic','def _both'),'_a_')
    c_head=_names(_span(xc,'def direct64','def _both'),'_c_')
    ref=_span(xs,'def _reference','def _apply')
    assert ref.count("    cfg={'name':Q_LABEL")==1 and 'BASE._HDR' in ref
    ref=ref.replace('BASE._HDR','_HDR').replace("    cfg={'name':Q_LABEL","    from . import entry63 as _q\n    cfg={'name':Q_LABEL")
    constants=_span(xs,'Q_RECIPE=','BASE=_q._lib_ground')
    assert 'Q-18651' in constants
    text='\n'.join([common,ACTION,ta,a_head,c_head,constants,ref,'_LAZY='+repr(bool(lazy)),INFERENCE])
    compile(text,'linked_xd64.py','exec',dont_inherit=True,optimize=0)
    linked={'spanver/plugin64.py':text.encode('utf8'),
        'spanver/sem64.py':sources['spanver/sem64.py'],'spanver/xd64.py':xd[:xd.index('def infer64(')].encode('utf8')}
    return linked,dict(derived_sources={n:sha(b) for n,b in linked.items()},shared_prefix_sha=sha(common.encode('utf8')),
          original_inputs=SOURCES,elide_unused=bool(lazy),recipe_guard=RECIPE)
