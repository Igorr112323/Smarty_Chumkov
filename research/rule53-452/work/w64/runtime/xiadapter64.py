"""Static XI adapters. The unmodified implementation remains the reference."""
from pathlib import Path
import json,sys,math,textwrap
HOME=Path(__file__).resolve().parent
sys.path.insert(0,str(HOME))
from bundle64 import sha,shafile,read,wrapper
from codec64 import exact_json
from special64 import semantic
PLAN='97451575c9405ea4f1d05073365b91f0c033905667e3bcc65ed24b2c725f7dc0'
LINK='1f5b1446664debeceb223e79fe347fa1cab94fa7894b8ed69b7d9617921f6b92'
WEIGHTS='45e6b0621c2a0ec7fd142e0297143d0dab2a1e217980ba4447d816d993eaf8d9'
RECIPE=[0,0,.7,0]
NAMES=('xi64.py','cost64.py','dual64.py','proof64.py','sem64.py')
RETAIN={'theta','conditional','recipe'}
SKIP={'exist','whole','order','can_rank'}
def require():
    assert shafile(HOME/'plan-xi.md')==PLAN
    assert shafile(HOME/'plan-specialize.md')=='4a8b73b521ca2165b8525f32bbdac58eb103d77ebca433c573b06e91a31a5309'
def pins():
    target=HOME.parent/'xi/link.json'
    assert shafile(target)==LINK
    return json.loads(read(target))['scripts']
def example():
    require()
    root=HOME.parent/'xi'
    files={n:read(root/'xiportable'/n) for n in NAMES}
    known=pins()
    assert shafile(root/'xiportable/entry63.py')==known['entry63.py']==wrapper.E2_SOURCE
    assert all(sha(b)==known[n] for n,b in files.items())
    files['plugin64.py']=b'from .xi64 import infer64\n'
    data=read(root/'models/XI-130.json')
    assert sha(data)==WEIGHTS
    model=json.loads(data)
    assert set(model)==RETAIN|SKIP and model['recipe']==RECIPE
    return files,model

def reduce_model(model,mode):
    if mode=='T0':
        smaller=model
    else:
        if model.get('recipe')!=RECIPE or not RETAIN<=set(model)<=RETAIN|SKIP:
            raise ValueError('Specialization is only valid for [0,0,0.7,0]')
        smaller={k:v for k,v in model.items() if k in RETAIN}
    if len(smaller['conditional'])!=2 or any(len(row)!=10 or any(type(x) not in (float,int) or not math.isfinite(x)
             for x in row) for row in (smaller['theta'],*smaller['conditional'])):
        raise ValueError('Expected three finite arrays of ten numbers')
    return smaller,dict(full=sha(exact_json(model)),active=sha(exact_json(smaller)),
        retained={k:sha(exact_json(v)) for k,v in smaller.items()},
        omitted={k:sha(exact_json(v)) for k,v in model.items() if k not in smaller},recipe=model['recipe'])

EXACT=r'''
def part64(a,pair,events,model):
    b,words=pair
    state,ch=cost.inputs(a,b,words,events,model)
    margin=state[2][1]-.10*state[6][5]+state[7][4]
    return margin,tuple(cost.decide(state,LEGACY)),ch
def decision64(doc,answer,model):
    blocks,op=prep64(doc,answer)
    return blocks,op
'''
SPECIAL=r'''
def _score64(scores):
    return .60+.32*math.tanh(4.*(math.fsum(scores)/len(scores)))
def part64(a,pair,events,model):
    ent,statements,agree=_bindings64()
    q=ent._lib_reach
    b,words=pair
    lm=b['lm']
    (bounds,delta,z,v,m),ch=q.inputs(a,b,words,events,model['theta'])
    score=ratio(lm,model['conditional'])
    explanation,listing=ent._lib_residual.style(a[bounds[0][2]:bounds[-1][3]+1])[:2]
    x=listing and not explanation
    y=any(w[4] and not t[5] for w,t in zip(words,lm))
    c=scal(len(words)/40.)
    s=scal(max(1,lm[0][0])/200.)
    g=z[1][3]-delta[3]
    rate=g+(.16*x+.10*y+.03*(s-c))
    risk=(1.-.25)*rate+.25*_score64(score)
    length=min(scal(max(1,sum(not unit[4] for unit in bounds))/3.),0.)
    starts={x[0] for x in bounds}
    upper=new=0
    for i,(word,line) in enumerate(zip(words,lm)):
        if word[4] or word[5] and i not in starts:
            upper+=1
            if not line[5]:new+=1
    V=new/max(1,upper)
    adjustment=.08*(V-.25)+.04*listing-.06*m[0]
    margin=risk-.10*length+adjustment
    raw=()
    if margin>=.70:
        loc=tuple(_score64(score[l:r]) for l,r,*_ in bounds)
        marks=blend(v[1],loc,.25)
        raw=ent._lib_ground.offsets(bounds,q.options(bounds,marks,.3,m)[3])
    return margin,tuple(agree(raw,m,events,2)),ch

def decision64(doc,answer,model):
    op=inspect64(doc,answer)
    if op[0]=='clear' or op[0]=='add' and op[1]==0 and op[2]==len(answer):
        return None,op
    ent,statements,agree=_bindings64()
    ev=statements(answer,doc)
    blocks=list(ent._lib_lean.prepare(answer,doc))
    evidence=ent._lib_resolve.slices(ev,[b['bounds'] for b,w in blocks])
    return list(zip(blocks,evidence,strict=True)),op
'''
INFER=r'''
from .product import token_rows64
def infer_channels64(doc,answer,model):
    if len(doc)>65536 or len(answer)>4096:raise ValueError('Shared E2 long path required')
    if tuple(model['recipe'])!=(0,0,.70,0):
        raise ValueError('Use the full interpreter for a different XI recipe')
    blocks,op=decision64(doc,answer,model)
    if blocks is None:
        channels=tuple(row[2] for row in token_rows64(answer,doc,model['theta']))
        return sem_apply((),op),(),channels
    spans=[]
    channels=[]
    for pair,events in blocks:
        margin,regions,ch=part64(answer,pair,events,model)
        spans.extend(regions)
        channels.extend(ch)
    return sem_apply(tuple(spans),op),(),tuple(channels)
def infer64(doc,answer,model):
    return infer_channels64(doc,answer,model)[0]
'''
def segment(s,start,end):
    i=s.index(start)
    return s[i:s.index(end,i)]
def linked(sources,mode):
    known=pins()
    for n in NAMES:
        if sha(sources['spanver/'+n])!=known[n]:raise ValueError('XI revision mismatch: '+n)
    def get(n):return sources['spanver/'+n+'64.py'].decode('utf8')
    xi,cost,dual,proof,sem=map(get,('xi','cost','dual','proof','sem'))
    base=segment(xi,'def sem_apply','def decide64')
    if mode=='T1':
        code=xi[:xi.index('BASES=')]+segment(xi,'LEGACY=','def _mean')+base+segment(xi,'def prep64','def generate64')+EXACT+INFER
        tree={k:v for k,v in sources.items() if not k.endswith('/xi64.py')}
    else:
        body=proof[:proof.index('VARIANTS=')]+segment(proof,'def agree','def decide')
        body=body.replace('from . import dual64 as du\n','')
        assert not 'du.' in body
        code='import math\nfrom functools import lru_cache\nfrom .sem64 import inspect64\n'
        code+='@lru_cache(maxsize=1)\ndef _bindings64():\n    from . import entry63 as ent\n'
        code+=textwrap.indent(body,'    ')+'\n    return ent,statements,agree\n'
        code+=segment(dual,'def logprob','def statistic')+segment(dual,'def blend','def decide')
        code+=segment(cost,'def scal','def inputs')+base+SPECIAL+INFER
        semdata=sem.encode('utf8') if mode=='T2' else semantic(sem.encode('utf8'))[0]
        tree={'spanver/sem64.py':semdata}
    compile(code,'assembled_xi64.py','exec',dont_inherit=True,optimize=0)
    tree['spanver/plugin64.py']=code.encode('utf8')
    return tree,dict(sources={n:sha(b) for n,b in tree.items()},selective_formula=mode!='T1',
        semantic_action_only=mode=='T3',allowed_recipe=RECIPE,legacy=[1,5,.10,4,.70,1])
