"""XGG. No training packages, pretrained dictionaries or private text in a predictor."""
import itertools
import math
from . import xx64 as xx
xm=xx.xm
xp=xx.xp
GAMMA=(.20,.50,1.)
BETA=(-.25,0.,.25,.60)
BIAS=(-.12,-.06,0.,.06,.12)
KAPPA=(0.,.75)
RIDGE=(4.,24.)
COL=(0,1,2,8,9,11,12,13,14,15,16,17,20,22,26,27,30,32,33,56,57,58,59,60)
GD=(0,0,2,0,2,2,3)
BASE=(0,1,2,3,4,5,2901,5137)
NCTRL=11
FIRST=31
def menu64():
    return ([(-1,i,0,0,0,0,0,0) for i in range(NCTRL)]
         + [(k,l,a,-1,1,2,0,1) for k,l,a in itertools.product(range(5),range(2),range(2))]
         + list(itertools.product(range(5),range(2),range(2),range(3),range(4),range(5),range(3),range(2))))

def vector(x,rows):
    """24 existing quantities plus eight aggregate features of the current answer."""
    def units(r):
        m,j,p,_,u,_,_,_,i=r[:9]
        c=r[12]
        return (u*(1-p),u*p,c*(j-m),c*(1-m)*i,c*p*(1-r[33]),u*r[33],
                c*(m-r[34])**2,c*abs(i-r[41]))
    return tuple(x[i] for i in COL)+tuple(round(4096*math.fsum(col)/len(rows))
                for col in zip(*(units(r) for r in rows)))

def _clip(x,v):return max(-v,min(v,x))

def project(x,head):
    mu,scale,main,diff=head
    u=tuple(_clip((a-b)/s,2.5) for a,b,s in zip(x,mu,scale,strict=True))
    return tuple(_clip(math.fsum(a*b for a,b in zip(u,w,strict=True)),1.5) for w in (main,diff))

def _head(raw,j):
    mu,scale,weights=raw
    e,w,l=weights[j]
    return mu,scale,e,tuple(a-b for a,b in zip(w,l,strict=True))

def _decide(base,possible,margin,e,b,recipe):
    k,h,a,g,t,u,d,v=recipe
    if not possible or g<0 or d==1 and base or d==2 and not base:return base
    m=margin+(GAMMA[g]*(e+BETA[t]*b)+BIAS[u])
    return base if m==0 else m>0

def _region(sample,rec,model,on):
    if not on:return lambda change:()
    order,spans=xx._options(sample[0],rec,((on,True),))
    if len(order[0])==1:return lambda change:on
    if 'xx' in model:
        rank,head=model['xx']
    else:
        rank,heads=model['locator'][1]
        head=heads[1]
    scores=xx.logits(rec,rank,head)
    whole=[row[0] for row in rec[3]]
    matrix=xx._risk_matrix(rec,spans)
    def choose(change):
        expected=xx._expected(scores,whole,-1.+change,matrix)
        out=xx._decision((order,spans,{(1,1,0):expected}),(0,1,1,0,1,1,2))
        if not out:raise ValueError('A relocated positive action was unexpectedly empty')
        return out
    return choose

def _control_recipe(j):
    from . import xgd64 as gd
    return gd.CONTROL[j]

def active_model(model,recipe):
    """Projection of a research model onto only the branches that can be taken."""
    k,h,a=recipe[:3]
    if k<0 and h<8:
        from . import xz64 as z
        out=z.active_model(model,_control_recipe(h))
    else:
        weak=k<0 and h==10
        out={key:model[key] for key in ('theta','conditional')}
        out['heads']={key:model['heads'][key] for key in xm.needed(15 if weak else 12,0)}
        if not weak:
            out.update(whole=model['whole'],hist=model['hist'],forest={'W':model['forest']['W']})
            r,heads=model['locator'][1]
            out['xx']=r,heads[1]
        if (k<0 and h==9) or (k>=0 and a==1):out['switch']=model['xz'][1]
        if k>=0:out['projection']=_head(model['gg'],2*k+h)
    out['schema']='xgg64.1'
    out['recipe']=recipe
    return out

def prep64(doc,answer):
    from . import xgd64 as gd
    return gd.prep64(doc,answer)

def _profile(a,pair,e,story,code,op,rec,model,doc):
    from . import xgd64 as gd
    old=gd._profile(a,pair,e,story,code,op,rec,model,doc)
    legacy,initial,possible,values,negative,positive=old
    sample=xm.sample64(a,pair,e,model)
    gate=xm.gate64(sample,model)
    assert (gate[12]>=.7)==initial
    region,xp_action=positive[:2]
    adjust=_region(sample,rec,model,xp_action)
    assert adjust(0.)==region
    xm_action=tuple(xm.cost.action(sample[0],1,1,True))
    score=values[0][0][2]
    keep=gd._take(initial,possible,score,2,0)
    base=(initial,keep)
    margins=(9.*(gate[12]-.70),(score-(-.08 if initial else 0.))/.44)
    ctrl=legacy+(region if initial else (),gd.decide_one(old,GD),xm_action if gate[15]>=.69 else ())
    assert (positive[3] if keep else ())==ctrl[9]
    x=vector(sample[2],rec[1])
    outputs=tuple(project(x,_head(model['gg'],i)) for i in range(10))
    actions=[]
    for e,b in outputs:
        both=(region,adjust(KAPPA[1]*b))
        actions.append((both,both if initial else (xm_action,xm_action)))
    return ctrl,base,possible,margins,outputs,tuple(actions)

def generate64(answer,storage,model):
    (blocks,op,records),(stories,coding),doc=storage
    return [_profile(answer,pair,events,story,coding,op,r,model,doc)
            for (pair,events),r,story in zip(blocks,records,stories,strict=True)],op

def decide_one(profile,recipe):
    k,h,a,g,t,u,d,v=recipe
    control,base,possible,margins,outputs,choices=profile
    if k<0:return control[h]
    j=2*k+h
    act=_decide(base[a],possible,margins[a],*outputs[j],recipe)
    return choices[j][a][v] if act else ()

def decide64(profiles,op,recipe):
    return xm.sem_apply(sum((decide_one(q,recipe) for q in profiles),()),op)

def _sample(answer,pair,events,model):
    state,channels=xm.cost.inputs(answer,*pair,events,model)
    risk=state[2][1]-.10*state[6][5]+state[7][4]
    return (state,risk,xm._features(answer,*pair,state,channels,risk)),channels

def _short(sample,coords,op,rec,model,coding):
    """Compact path. The XGA-backed predictor does not use the coding branch."""
    recipe=model['recipe']
    k,h,a,g,t,u,d,v=recipe
    raw=tuple(xm.cost.action(sample[0],1,1,True))
    if k<0 and h==10:
        changes={key:xm._logit(sample[2],model['heads'][key]) for key in xm.needed(15,0)}
        return raw if sample[1]+xm._delta('veto',changes)>=.69 else ()
    gates=xm.gate64(sample,model)
    if k<0:
        if h not in (8,9):raise ValueError('Legacy action requires its own projection')
        a=int(h==9)
    gate=gates[12]
    initial=active=gate>=.70
    margin=9.*(gate-.70)
    off=tuple(xm.cost.action(sample[0],1,1,False))
    if raw:
        w=.5*(xm._logit(sample[2],model['whole'])+xp._eval(sample[2],model['forest']['W']))
        on=xp._new(sample,model,xm._whole(sample[0]),w,(7,))[0]
    else:on=()
    possible=not xm.sem_apply(off,op) and bool(xm.sem_apply(on,op))
    if a and possible:
        from . import xz64 as z
        item=z.compute(gate,1,z.width(coords,on),coding(),(),model['switch'],True)
        _,_,sign,prior,offset=item
        value,f,p,penalty,j=(sign*(x+.25*y) for x,y in zip(prior,offset,strict=True))
        score=value+.1*f+.1*p+.2*penalty+.1*j
        margin=(score-(-.08 if initial else 0.))/.44
        active=score>=-.08 if initial else score>0.
    shift=0.
    if k>=0:
        x=vector(sample[2],rec[1])
        er,br=project(x,model['projection'])
        active=_decide(active,possible,margin,er,br,recipe)
        shift=KAPPA[v]*br
    if not active:return ()
    if a and not initial:return raw
    return _region(sample,rec,model,on)(shift)

def _direct(doc,answer,model,channels):
    if not isinstance(doc,str) or not isinstance(answer,str):raise TypeError('Expected two strings')
    if len(doc)>65536 or len(answer)>4096:raise ValueError('Shared E2 route Q-18651 required')
    if 'gg' in model:model=active_model(model,model['recipe'])
    if model.get('schema')!='xgg64.1':raise ValueError('Missing XGG active projection')
    k,h=model['recipe'][:2]
    legacy=k<0 and h<8
    blocks,op=xm.prep64(doc,answer)
    if op[0]=='clear' and not channels:return ()
    source=None;bank=None;coding=None;out=[];rows=[]
    def get_code():
        nonlocal coding
        if coding is None:
            from .coding64 import evidence
            coding=evidence(doc,answer)
        return coding
    for pair,events in blocks:
        sample,ch=_sample(answer,pair,events,model)
        if channels:rows.extend(ch)
        rec=None
        if 'xx' in model or 'projection' in model:
            if source is None:source=xx._support(xm.clean_document(doc))
            rec=xx.record(answer,pair,source)
        coords=pair[0]['coords']
        if legacy:
            from . import xz64 as z
            r=_control_recipe(h)
            proof=None
            if z.need_e(r):
                if bank is None:bank=z.mf.Source(doc)
                proof=z.mf.describe(pair,bank)
            code=get_code() if r[0]>=0 and r[0]!=4 else ((),())
            local=z.one64(sample,coords,proof,code,op,rec,dict(model,recipe=r))
        else:local=_short(sample,coords,op,rec,model,get_code)
        out.extend(local)
    spans=xm.sem_apply(tuple(out),op)
    return (spans,tuple(rows)) if channels else spans

def infer64(doc:str,answer:str,model:dict)->tuple[tuple[int,int],...]:
    """No external model or lexicon. Zero-based inclusive Unicode coordinates."""
    return _direct(doc,answer,model,False)

def infer_features64(doc:str,answer:str,model:dict):
    """Return inclusive spans with five source channels per whitespace token."""
    return _direct(doc,answer,model,True)
