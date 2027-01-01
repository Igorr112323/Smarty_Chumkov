"""XZ. Predict the marginal gain from switching an answer-level decision. Standard library only."""
from .evidence34 import _once66
import math,itertools
from . import xm64 as xm, xp64 as xp, xx64 as xx, motifs64 as mf, coding64 as code

KIND=tuple(range(5))
ALPHA=(.25,.50,.85)
BIAS=(-.08,-.04,0.,.04,.08,.12)
GUARD=((0.,0.,0.,0.),(.15,0.,0.,0.),(0.,.25,.25,0.),(.08,.10,.20,.15),(0.,.10,.10,.40))
DIRECTION=(0,1,-1)
COST=(0.,.05,.12)
LOCATION=(0,1)
XX_RECIPE=(2,1,1,0,1,1,2)
STUB=tuple((-1,j,0,0,0,0,int(j in (3,5))) for j in range(6))
SPEED=(2,1,2,3,0,1,1)

def menu64():
    return list(STUB)+list(itertools.product(KIND,range(3),range(6),range(5),range(3),range(3),LOCATION))

def anchor(recipe):
    k,a,b,h,d,c,l=recipe
    return a if k<0 else 2+2*(k==3)+l

def need_e(recipe):
    return recipe[1] in (4,5) if recipe[0]<0 else recipe[0]>=2

def prep64(doc,answer):
    if len(doc)>65536 or len(answer)>4096:raise ValueError('Shared E2 route Q-18651 required')
    return xx.prep64(doc,answer)

def sample_channels(answer,pair,events,model):
    state,ch=xm.cost.inputs(answer,*pair,events,model)
    r=state[2][1]-.10*state[6][5]+state[7][4]
    return (state,r,xm._features(answer,*pair,state,ch,r)),ch

def _r(sample,model,index):
    name,amount=xm.RANGES[index]
    changes={k:xm._logit(sample[2],model['heads'][k]) for k in xm.needed(index,0)}
    return sample[1]+amount*xm._delta(name,changes)

def _whole(sample,model,ae,use_xp):
    if not ae:return ()
    whole=xm._whole(sample[0])
    old=xm._logit(sample[2],model['whole'])
    if not use_xp:return xm._choose(sample,model,ae,whole,(xm.OPTIONS[5],))[0]
    new=xp._eval(sample[2],model['forest']['W'])
    return xp._new(sample,model,whole,.5*(old+new),(7,))[0]

def localize(sample,record,model,raw):
    """Run XX-1208 only on an already selected nonempty XP action."""
    if not raw:return ()
    order,spans=xx._options(sample[0],record,((raw,True),))
    if len(order[0])==1:return raw
    if 'xx' in model:
        rank,head=model['xx']
    else:
        rank,heads=model['locator'][1]
        head=heads[1]
    logits=xx.logits(record,rank,head)
    whole=[row[0] for row in record[3]]
    matrix=xx._risk_matrix(record,spans)
    expected=xx._expected(logits,whole,xx.BROAD[0],matrix)
    profile=(order,spans,{(1,1,0):expected})
    result=xx._decision(profile,(0,*XX_RECIPE[1:]))
    if not result:raise ValueError('XX suppressed an active decision')
    return result

def e_stats(story,model):
    obs=mf.observations(story,{'E':model['law']},('E',))
    direct=mf.direct(obs)
    delta=.5*mf.clip(direct/9.,.15)
    a,b=obs['E']
    avg=mf._avg
    return delta,(direct,avg(a),avg(b),avg([abs(x) for x in a]),avg([abs(x) for x in b]),
                 avg([x*y for x,y in zip(a,b)]),max(a)-min(a),max(b)-min(b))

def width(coords,spans):
    return sum(any(l<=x<=h or l<=y<=h for l,h in spans) for x,y in coords)/len(coords)

def vector(k,coding,stats,g,w):
    first,extra=coding
    vals=[];links=[]
    if k!=4:
        vals.extend(first)
        links.extend((first[3],first[6],first[12]-first[13]))
        if k!=0:
            vals.extend(extra)
            links.extend((extra[11],extra[19],extra[21]))
    if k in (2,4):
        vals.extend(stats)
        links.extend((stats[0],stats[1],stats[2]))
    m=mf.clip(5.*(g-.70),1.)
    # Pure interaction terms with the prior margin and the XP-active width.
    # No XX predictions or parameters are used here.
    vals.extend(m*x for x in links)
    vals.extend((w-.5)*x for x in links)
    return tuple(round(v*4096.) for v in vals)

def prior(g):
    s=1 if g<.70 else -1
    p=1./(1.+math.exp(-mf.clip(math.log(13./27.)+9.*(g-.70),6.)))
    return (s*(2.*p-.65),s*(p-1.),0.,0.,0.)

def _offset(x,s,head):
    mu,scale,plus,minus=head
    values=tuple(mf.clip((v-u)*r,3.) for v,u,r in zip(x,mu,scale,strict=True))+(1.,)
    weights=plus if s>0 else minus
    return tuple(math.fsum(q*r for q,r in zip(values,line,strict=True)) for line in weights)

def compute(g,k,w,coding,stats,head,possible):
    s=1 if g<.70 else -1
    offset=_offset(vector(k,coding,stats,g,w),s,head) if possible else (0.,)*5
    return (g>=.70,possible,s,prior(g),offset)

def gain(item,ia,ib,ih):
    _,_,s,b,offset=item
    z=tuple(base+ALPHA[ia]*value for base,value in zip(b,offset,strict=True))
    add=math.fsum(x*t for x,t in zip(z[1:],GUARD[ih],strict=True))
    return z[0]+add+s*BIAS[ib]

def choose(item,recipe):
    k,a,b,h,d,c,loc=recipe
    base,possible,s,_,_=item
    if not possible or DIRECTION[d] not in (0,s):return base
    return not base if gain(item,a,b,h)>COST[c] else base

def adjustable(off,on,op):
    return not xm.sem_apply(off,op) and bool(xm.sem_apply(on,op))

@_once66
def observed(sample,coords,op,model):
    state=sample[0]
    off=tuple(xm.cost.action(state,1,1,False))
    ae=tuple(xm.cost.action(state,1,1,True))
    on=_whole(sample,model,ae,True)
    return _r(sample,model,12),width(coords,on),off,on,adjustable(off,on,op),ae

def describe64(doc,answer,storage):
    source=mf.Source(doc)
    stories=[mf.describe(pair,source) for pair,events in storage[0]]
    return stories,code.evidence(doc,answer)

def text_features(sample,story,coding,op,model):
    g,w,off,on,possible,ae=observed(sample,story[2],op,model)
    de,stats=e_stats(story,model)
    return [vector(k,coding,stats,g+(de if k==3 else 0.),w) for k in KIND]

def profile64(sample,story,coding,op,record,model):
    g,w,off,on,possible,ae=observed(sample,story[2],op,model)
    de,stats=e_stats(story,model)
    m=_whole(sample,model,ae,False)
    present=(on,localize(sample,record,model,on))
    controls=(m if g>=.70 else off,ae if _r(sample,model,15)>=.69 else off,
              *(action if g>=.70 else off for action in present),
              *(action if g+de>=.70 else off for action in present))
    items=[compute(g+(de if k==3 else 0.),k,w,coding,stats,model['xz'][k],possible) for k in KIND]
    return controls,off,present,items

def generate64(answer,storage,observations,model):
    blocks,op,records=storage
    stories,coding=observations
    return [profile64(xm.sample64(answer,pair,e,model),story,coding,op,rec,model)
            for (pair,e),story,rec in zip(blocks,stories,records,strict=True)],op

def decide_one(profile,recipe):
    controls,off,on,items=profile
    k=recipe[0]
    if k<0:return controls[recipe[1]]
    return on[recipe[-1]] if choose(items[k],recipe) else off

def decide64(profiles,op,recipe):
    return xm.sem_apply(sum((decide_one(profile,recipe) for profile in profiles),()),op)

def active_model(model,recipe):
    k=recipe[0]
    control=anchor(recipe)
    out=dict(schema='xz64.1',theta=model['theta'],conditional=model['conditional'],recipe=recipe)
    out['heads']={key:model['heads'][key] for key in xm.needed(15 if control==1 else 12,0)}
    if control!=1:
        out.update(whole=model['whole'],hist=model['hist'])
    if control>=2:out['forest']={'W':model['forest']['W']}
    if recipe[-1]:
        rank,heads=model['locator'][1]
        out['xx']=(rank,heads[1])
    if need_e(recipe):out['law']=model['law']
    if k>=0:out['switch']=model['xz'][k]
    return out

def one64(sample,coords,story,coding,op,record,model):
    recipe=model['recipe']
    k=recipe[0]
    control=anchor(recipe)
    if control<2:
        old=(12,.70,7) if control==0 else (15,.69,0)
        return xm.one64(sample,dict(model,recipe=old))
    g,w,off,on,possible,ae=observed(sample,coords,op,model)
    stats=()
    if need_e(recipe):
        de,stats=e_stats(story,model)
        if control>=4:g+=de
    active=g>=.70
    if k>=0 and possible:
        item=compute(g,k,w,coding,stats,model['switch'],True)
        active=choose(item,recipe)
    if not active:return off
    return localize(sample,record,model,on) if recipe[-1] else on

def _direct(doc,answer,model,features):
    if not isinstance(doc,str) or not isinstance(answer,str):raise TypeError('Expected two strings')
    if len(doc)>65536 or len(answer)>4096:raise ValueError('Shared E2 route Q-18651 required')
    if 'xz' in model:model=active_model(model,model['recipe'])
    recipe=model['recipe']
    k=recipe[0]
    blocks,op=xm.prep64(doc,answer)
    if op[0]=='clear' and not features:return ()
    source=None;support=None;coding=((),());out=[];vectors=[]
    if blocks and k>=0 and k!=4:coding=code.evidence(doc,answer,k!=0)
    for pair,events in blocks:
        sample,ch=sample_channels(answer,pair,events,model)
        if features:vectors.extend(ch)
        story=None;record=None
        if need_e(recipe):
            if source is None:source=mf.Source(doc)
            story=mf.describe(pair,source)
        if recipe[-1]:
            if support is None:support=xx._support(xm.clean_document(doc))
            record=xx.record(answer,pair,support)
        coords=pair[0]['coords']
        out.extend(one64(sample,coords,story,coding,op,record,model))
    result=xm.sem_apply(tuple(out),op)
    return (result,tuple(vectors)) if features else result

def infer64(doc:str,answer:str,model:dict)->tuple[tuple[int,int],...]:
    """Zero-based inclusive Unicode spans, no corpus or batch state."""
    return _direct(doc,answer,model,False)

def infer_features64(doc:str,answer:str,model:dict):
    """Identical spans and five numerical channels for each whitespace token."""
    return _direct(doc,answer,model,True)
