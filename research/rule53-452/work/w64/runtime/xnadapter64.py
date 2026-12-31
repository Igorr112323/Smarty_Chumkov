"""XN-6229 adapter. Checked against the pinned complete algorithm on generated inputs."""
from pathlib import Path
import sys,json,math
HOME=Path(__file__).resolve().parent
sys.path.insert(0,str(HOME))
from bundle64 import sha,shafile,wrapper,read,json_bytes
from codec64 import exact_json
from compute64 import exact
import xmadapter64 as xm
import fastxm64 as fast
from xmadapter64 import header,segment
PLAN='eb12e318c9523ab6c4aef67bff0df227fed38ecc7d5bc2746802cd533f25fd8c'
WEIGHTS='12eaa7ca6d4a6b5c027db86b91e71f08336fbc3c0629bdef7494bfdc365ddd00'
SOURCES={**xm.SOURCES,'xn64.py':'e7c49351b0f2217b74a51888ff005002d546334b3047ed3cfefcef61ae8343da',
    'premise64.py':'b8e29ec349e9a47b7693194bac74235b9db45150f8347a3fee283f19a7c9a8e7'}
LINK=sha(exact_json(SOURCES))
RECIPE=[12,.70,97]
MODE=(2,.5,.3,(1.2,.3,.25),True)
def require():
    assert shafile(HOME/'plan-xn.md')==PLAN
    fast.require()
def example():
    require()
    root=HOME.parent/'xn'
    base=root/'transport/spanver'
    files={n:read(base/n) for n in SOURCES}
    assert all(sha(b)==SOURCES[n] for n,b in files.items())
    assert shafile(base/'entry63.py')==wrapper.E2_SOURCE
    assert shafile(root/'xn64.py')==SOURCES['xn64.py']
    files['plugin64.py']=b'from .xn64 import infer64\n'
    content=read(root/'models/XN-6229.json')
    assert sha(content)==WEIGHTS
    model=json.loads(content)
    assert model['recipe']==RECIPE and content==exact_json(model)
    _,common=xm.example()
    assert exact_json(common_xm(model))==exact_json(common)
    return files,model
def common_xm(model):
    return dict({k:v for k,v in model.items() if k!='location'},recipe=xm.RECIPE)
def check(model,mode):
    if mode not in ('W0','W1','W2','W3'):raise ValueError(mode)
    if model.get('recipe')!=RECIPE:raise ValueError('This version requires XN [12,.70,97]')
    _,common=xm.check(common_xm(model))
    loc=model['location']
    if set(loc)!={'coefficients','freq','inv'}:raise ValueError('Full original XN weights required as input')
    if len(loc['freq'])!=3 or not all(type(v) in (int,float) and math.isfinite(v) and v>=0 for v in loc['freq']):
        raise ValueError('Three nonnegative finite frequencies required')
    if not sum(loc['freq'][:2]):raise ValueError('Nonzero probability needed for two-unit input')
    active=model if mode=='W0' else dict(model,location={'freq':loc['freq']})
    return active,dict(full=sha(exact_json(model)),active=sha(exact_json(active)),common_xm=common['full'],
        retained={**{k:sha(exact_json(v)) for k,v in active.items() if k!='location'},
                  **{'location.'+k:sha(exact_json(v)) for k,v in active['location'].items()}},
        omitted={'location.'+k:sha(exact_json(v)) for k,v in loc.items() if k not in active['location']},
        recipe=model['recipe'],method=MODE)

UNITS=r'''def _units64(bounds):
    group=(len(bounds)+15)//16
    return [(bounds[j][2],bounds[min(j+group,len(bounds))-1][3]) for j in range(0,len(bounds),group)]
def _prob64(model,n):
    return _norm([model['freq'][_type(j,n)] for j in range(n)])
'''

RANK=r'''def _rank(model,rows,s):
    if s!=2:raise ValueError('Only rank type 2 is registered')
    return _prob64(model,len(rows))
def _rank_one64(sample,model,on):
    units=_units64(sample[0][0])
    return _ranked(sample,model,on,units,[None]*len(units),((2,.5,.3,(1.2,.3,.25),True),))[0]
'''

SINGLE=r'''    if len(pred)==1:
        a,b=pred[0]
        overlap=max(0,min(b,d)-max(a,c)+1)
        j=int(2*overlap>=max(b,d)-min(a,c)+1)
        h=int(2*overlap>=d-c+1)
        p=b-a+1
        return j-.32*0,2.*overlap/(p+d-c+1),h,p/width
'''

CHOOSE=r'''def _rank_one64(sample,model,on):
    state,_,x=sample
    bounds,m,_,_,events=state
    units=_units64(bounds)
    if len(units)==1:return on
    u,v=units[0][0],units[-1][1]
    width=v-u+1
    agree=_bindings64()[2]
    def adjust(item):return tuple(agree(item,m,events,2))
    spans=[on]
    seen={on}
    whole=_whole(state)
    if whole and whole not in seen:
        spans.append(whole)
        seen.add(whole)
    for k,(l,h) in enumerate(units):
        for a,b in units[k:]:
            z=adjust(((l,b),))
            if z and z not in seen:
                spans.append(z)
                seen.add(z)
    prob=_prob64(model['location'],len(units))
    ls=sorted(range(len(prob)),key=lambda i:-prob[i])[:2]
    i,j=sorted(ls)
    if j-i>=2 and prob[ls[1]]>=.65*prob[ls[0]]:
        both=adjust((units[i],units[j]))
        if len(both)==2 and both not in seen:spans.append(both)
    if len(spans)==1:return on
    hist=_distribution(state,model['hist'],True)
    mass=[p for g,p in hist]
    odds=math.exp(max(-60.,min(60.,_logit(x,model['whole']))))
    pay=(1.2,.3,.25)
    def score(z):
        a=_payoff(z,(u,v),width)
        b=_avg_cost([_payoff(z,g,width) for g,p in hist],mass)
        c=_avg_cost([_payoff(z,g,width) for g in units],prob)
        return round((.3*odds*_value(a,pay)+.5*_value(b,pay)+(1.-.5)*_value(c,pay))/(1.+.3*odds),12)
    return max(spans,key=score)
'''

def linked(sources,mode):
    if mode not in ('W1','W2','W3'):raise ValueError(mode)
    if any(sha(sources['spanver/'+n])!=h for n,h in SOURCES.items()):raise ValueError('XN source changed')
    if sources['spanver/plugin64.py']!=b'from .xn64 import infer64\n':raise ValueError('XN wrapper changed')
    xn=sources['spanver/xn64.py'].decode('utf8')
    tree,detail=xm.linked(sources,'U2')
    tree,detail=fast.optimize(tree,detail,mode!='W1')
    s=tree['spanver/plugin64.py'].decode('utf8')
    actions=segment(s,'def _distribution','def _reference_expect')+segment(s,'def _whole','def _expect')
    actions+=segment(xn,'def _norm','def _rank(')+UNITS
    payoff=segment(xn,'def _payoff','def _ranked')
    if mode=='W1':
        ranked=segment(xn,'def _ranked','def _options')
        ranked=exact(ranked,'bounds,m,_,_,_,events,*_=state','bounds,m,_,_,events=state')
        ranked=exact(ranked,'xm.proof.agree','_bindings64()[2]')
        for k in ('_whole','_distribution','_logit'):ranked=exact(ranked,'xm.'+k,k)
        actions+=payoff+ranked+RANK
    else:
        actions+=exact(payoff,'    c,d=g\n','    c,d=g\n'+SINGLE)+CHOOSE
    s=s[:s.index('def _project')]+actions+'\n'+s[s.index('def _score64'):]
    s=s[:s.index('    if not active or not out:')]+'''    if not active or not out or len(bounds)<=1:return gate,out
    return gate,_rank_one64((state,margin,x),model,out)

'''+s[s.index('def part64('):]
    s=exact(s,"tuple(model['recipe'])!=(12,.70,7)","tuple(model['recipe'])!=(12,.70,97)")
    s=exact(s,'different XM recipe','different XN recipe')
    assert all(k not in s for k in ('premise64','_surface','_choose(','_expect(','_candidates(','xm.'))
    compile(s,'xn-specialized.py','exec')
    tree['spanver/plugin64.py']=s.encode('utf8')
    return tree,dict(detail,sources={k:sha(b) for k,b in tree.items()},allowed_recipe=RECIPE,
        xn_plan=PLAN,option=MODE,surface='positions-only',direct_rank=mode!='W1',rank_type=2)
