"""XU. Two directional alignment of statements, then a competition between mutually exclusive outcomes."""
import math
from . import xp64 as xp,xm64 as xm
GATES=xp.GATES
CUTS=xp.CUTS
MODES=((0,0.),)+tuple((k,c) for k in (1,2,3) for c in (.5,1.))
_NEG=frozenset(('не','ни','нет','никогда','без','нельзя','невозможно','отсутствует','запрещено','отказ','никто','ничего'))
def _neg(words):return any(t[0] in _NEG or t[1].startswith(('отсутств','исключ','отмен','запре','опроверг')) for t in words)
def _rare(t):return t[3] or t[4] or t[5]
def _index(d):
    exact={};approx={};meta=[];cache={}
    for loc,groups in xm.cost.base._segments(d):
        for l,h in groups:
            words=[xm.cost.base._norm(loc[i][2],cache) for i in range(l,h)]
            s=len(meta)
            meta.append((_neg(words),{t[0] for t in words if t[4]},{t[1] for j,t in enumerate(words) if j and t[5] and not t[4]}))
            for j,t in enumerate(words):
                if not _rare(t) or not t[1]:continue
                hit=(s,j,t[0])
                exact.setdefault(t[1],[]).append(hit)
                if not t[4] and len(t[0])>5:approx.setdefault(t[0][:5],[]).append(hit)
    return exact,approx,meta
def _find(word,idx):
    low,key,_,_,num,_=word
    exact,approx,_=idx
    hits=exact.get(key)
    loose=not hits
    if loose:
        if num or len(low)<=5:return ()
        hits=approx.get(low[:5],())
    n=len(hits)
    if n>24:hits=[hits[(n-1)*i//23] for i in range(24)]
    return tuple((s,j,.55 if loose else 1. if low==other else .88) for s,j,other in hits)
def _pass(rows,step):
    found=[None]*len(rows)
    for i in (range(len(rows)) if step==1 else range(len(rows)-1,-1,-1)):
        best=[]
        for s,j,w in rows[i]:
            value=0.
            for k in range(1,5):
                t=i-step*k
                if not 0<=t<len(rows):break
                for u,p,q in found[t]:
                    if s!=u:continue
                    gap=(j-p)*step
                    if 1<=gap<=18:
                        candidate=q-.16*(k-1)-.09*abs(gap-k)-.025*(gap-1)
                        if candidate>value:value=candidate
            best.append((s,j,value+w))
        found[i]=best
    return found
def _align(words,idx):
    useful=[t for t in words if _rare(t)]
    nums=set(t[0] for t in useful if t[4])
    names=set(t[1] for t in words[1:] if t[5] and not t[4])
    rows=[_find(t,idx) for t in useful]
    maxpath=-1.;winning=-1
    left=_pass(rows,1);right=_pass(rows,-1)
    all_scores={};path={};values=[];coherent=[];covered=[];peaks=[]
    for row,le,ri in zip(rows,left,right,strict=True):
        single=max((w for s,j,w in row),default=0.)
        values.append(single)
        covered.append({s for s,j,w in row})
        here={};best=0.
        for (s,j,w),(_,_,l),(_,_,r) in zip(row,le,ri,strict=True):
            score=l+r-w
            if score>maxpath:winning=s;maxpath=score
            if score>best:best=score
            path[s]=max(path.get(s,0.),score)
            here[s]=max(here.get(s,0.),w)
        coherent.append(best)
        for s,w in here.items():all_scores[s]=all_scores.get(s,0.)+w
        peaks.append(len(here))
    n=max(1,len(rows));z=max(0.,maxpath)/n
    strongest=sorted(all_scores.values(),reverse=True)+[0.,0.]
    runner=(sorted(path.values(),reverse=True)+[0.,0.])[1]/n
    support=math.fsum(values)/n
    dominant=all_scores.get(winning,0.)/n
    lack=[not y for y in values]
    negative=_neg(words);polarity=missing=nmissing=0
    docdigits=docnames=False
    if winning>=0:
        neg,digits,people=idx[2][winning]
        docdigits=bool(digits);docnames=bool(people)
        missing=len(nums-digits)/max(1,len(nums))
        nmissing=len(names-people)/max(1,len(names))
        polarity=negative!=neg
    return winning,(support,z,dominant,strongest[0]/n,(strongest[0]-strongest[1])/n,z-runner,support-z,
       strongest[0]/n-z,xm._mean(coherent)/n, sum(v>=.5*max(1.,maxpath) for v in coherent)/n,
       xm._longest(lack)/n,xm._longest([winning in ss for ss in covered])/n,
       sum(lack)/n,sum(v>0 and v<.88 for v in values)/n,sum(m==1 for m in peaks)/n,
       sum(not (a&b) for a,b in zip(covered,covered[1:]) if a and b)/max(1,n-1),
       sum(0<j<n-1 and lack[j] and covered[j-1]&covered[j+1]!=set() for j in range(len(lack)))/n,
       bool(nums),bool(names),negative,polarity,missing,nmissing,docdigits*missing,docnames*nmissing)
def _locations(b,ev):
    pairs=[(l,h) for l,h,t,k in ev if l<=h]
    if not pairs:pairs=[(l,h) for _,_,l,h,_ in b['bounds']]
    if len(pairs)>24:
        n=len(pairs)
        pairs=[(pairs[n*j//24][0],pairs[n*(j+1)//24-1][1]) for j in range(24)]
    return tuple(pairs)
def _facts(pair,ev,idx):
    b,words=pair
    pieces=[]
    def regions(locations):
        for l,h in locations:
            positions=[j for j,(x,y) in enumerate(b['coords']) if x<=h and l<=y]
            if not positions:continue
            a=positions[0];z=positions[-1]+1
            sent,vec=_align(words[a:z],idx)
            pieces.append((l,h,a,z,sent,vec))
    regions(_locations(b,ev))
    if not pieces:regions(((b['bounds'][0][2],b['bounds'][-1][3]),))
    assert pieces
    return tuple(pieces)
def prep64(doc,answer):
    blocks,op=xm.prep64(doc,answer)
    idx=_index(xm.clean_document(doc))
    return blocks,op,[_facts(pair,ev,idx) for pair,ev in blocks]
def _features(a,pair,events,model,pieces):
    b,words=pair
    state,ch=xm.cost.inputs(a,b,words,events,model)
    bounds,m,rates,local,laws,ev,scale,extra=state
    r=rates[1]-.10*scale[5]+extra[4]
    x=xm._features(a,b,words,state,ch,r)
    size=len(pieces);n=len(words)
    sources=[t[4] for t in pieces];valid=[s for s in sources if s>=0]
    distinct=set(valid);power=sum(valid.count(t)**2 for t in distinct)/max(1,len(valid)**2)
    rows=[];spans=[]
    avg=xm._mean
    for j,(l,h,start,end,s,feat) in enumerate(pieces):
        spans.append((l,h))
        near=[t for t in (j-1,j+1) if 0<=t<size]
        risk=avg([y for (u,v,*_),y in zip(bounds,local) if u<end and start<v])
        signal=[avg(col) for col in zip(*ch[start:end])]
        gap=feat[1]-avg([pieces[t][5][1] for t in near] or [feat[1]])
        aligned=any(s>=0 and s==sources[t] for t in near)
        distance=min([abs(s-sources[t]) for t in near if s>=0 and sources[t]>=0] or [4])
        same=sum(t==s and s>=0 for t in sources)/size
        text=a[l:h+1].lower()
        event=[(t,v) for p,q,t,v in ev if p<=h and q>=l]
        exact=any(t=='=' for t,v in event)
        check=any(t and t!='=' and v>=2 for t,v in event)
        rows.append((*feat,risk,*signal,aligned,min(distance,4)/4,same,gap,
                      exact,check,(end-start)/n,math.log1p(end-start),j/max(1,size-1),
                      j==0,j==size-1,bool(xm.HEDGE.search(text)),bool(xm.EXACT.search(text)),
                      bool(xm.REF.search(text)),bool(xm.DISCOURSE.search(text)),
                      (1.-feat[1])*risk,feat[20]*feat[0],feat[21]*feat[0]))
    mass=[(p[3]-p[2])/sum(t[3]-t[2] for t in pieces) for p in pieces]
    mean=[math.fsum(u*ww for u,ww in zip(v,mass)) for v in zip(*rows)]
    cols=(0,1,2,4,5,6,10,12,13,15,16,20,21,22,25,26,27,28,29,30)
    pool=[(mean[t],max(z[t] for z in rows)-min(z[t] for z in rows)) for t in cols]
    summary=(r,abs(r-.7),math.log1p(n),math.log1p(b['lm'][0][0]),math.log(size),m[0],bool(m[1]),
      power,len(valid)/size,len(distinct)/size,max(mass),sum(u*u for u in mass),
      sum(s!=t and min(s,t)>=0 for s,t in zip(sources,sources[1:]))/max(1,size-1),
      sum(s>t>=0 for s,t in zip(sources,sources[1:]))/max(1,size-1),*[t for v in pool for t in v])
    quant=lambda a:tuple(map(xm._round,a))
    ux=[quant((*row,*(row[t]-mean[t] for t in cols))) for row in rows]
    return (state,r,x),(quant(summary),tuple(ux),tuple(spans))
def _z(r):return max(-3.,min(3.,9.*(r-.70)-.55))
def _joint(features,r,head):
    g,u,spans=features
    mu,inv,common,broad,loc_mu,loc_inv,local=head
    e=xm._logit(g,(mu,inv,common))
    w=math.log(2./3.)+xm._logit(g,(mu,inv,broad))
    norm=math.log(3.*len(u))
    logits=[xm._logit(v,(loc_mu,loc_inv,local))-norm for v in u]
    top=max(logits)
    base=[math.exp(t-top) for t in logits]
    mass=math.fsum(base)
    peak=top+math.log(mass)
    high=max(peak,w)
    correction=e+high+math.log(math.exp(w-high)+math.exp(peak-high))
    return correction,w-peak,tuple(v/mass for v in base)
def _gate(old,joint):
    e,d,q=joint
    values=(0.,e,e+.5*(max(q)-1./len(q)),min(0.,e))
    return tuple(old+coeff*xp._change(values[t]) for t,coeff in MODES)
def _options(sample,model):
    state,r,x=sample
    on=tuple(xm.cost.action(state,1,1,True))
    if not on:return (on,on,on),0.
    old=xm._logit(x,model['whole'])
    value=.5*(old+xp._eval(x,model['forest']['W']))
    whole=xm._whole(state)
    return (on,xp._new(sample,model,whole,old,(7,))[0],xp._new(sample,model,whole,value,(7,))[0]),value
def _select(state,spans,joint,previous):
    base,score=previous
    if not base[0]:return (base[0],)*10
    fallback=base[-1]
    _,d,q=joint
    order=sorted(range(len(q)),key=lambda j:-q[j])
    first=order[0];border=math.log(q[first])
    agree=lambda ranges:tuple(xm.proof.agree(ranges,state[1],state[5],2)) or fallback
    one=agree((spans[first],))
    two=one if d<=border+.5 else fallback
    if d<=border+.5:
        for j in order[1:]:
            if abs(j-first)<=1:continue
            if q[j]>=.65*q[first]:two=agree(tuple(sorted((spans[first],spans[j]))))
            break
    return (*base,*(one if z<=border+adj else fallback for z in (d,.5*(d+score)) for adj in (-.5,.5,1.5)),two)
def profile64(sample,features,model):
    gates=xm.gate64(sample,model)
    off=tuple(xm.cost.action(sample[0],1,1,False))
    options=_options(sample,model)
    def make(head):
        joint=_joint(features,sample[1],head)
        return tuple(_gate(gates[j],joint) for j in GATES),off,_select(sample[0],features[-1],joint,options)
    return tuple(make(h) for h in model['joint'])
def generate64(a,storage,model):
    blocks,op,alignments=storage
    return [profile64(*_features(a,pair,ev,model,v),model) for (pair,ev),v in zip(blocks,alignments,strict=True)],op
def decide64(profiles,op,recipe):
    j,*rest=recipe
    return xp.decide64([line[j] for line in profiles],op,rest)
def _action(sample,features,model):
    j,g,ix,cut,mode=model['recipe']
    state,r,x=sample
    if g:
        key,amount=xm.RANGES[g]
        r+=amount*xm._delta(key,{k:xm._logit(x,model['heads'][k]) for k in xm.needed(g,0)})
    if ix or mode>2:
        joint=_joint(features,sample[1],model['joint'][j])
        if ix:r=_gate(r,joint)[ix]
    flag=r>=cut
    on=tuple(xm.cost.action(state,1,1,flag))
    if not flag or not on or not mode:return on
    if mode<=2:
        score=xm._logit(x,model['whole'])
        if mode==2:score=.5*(score+xp._eval(x,model['forest']['W']))
        return xp._new(sample,model,xm._whole(state),score,(7,))[0]
    return _select(state,features[-1],joint,_options(sample,model))[mode]
def infer64(doc,answer,model):
    if len(doc)>65536 or len(answer)>4096:raise ValueError('Shared E2 long path required')
    blocks,op,aligned=prep64(doc,answer)
    if op[0]=='clear':return ()
    spans=sum((_action(*_features(answer,pair,e,model,v),model) for (pair,e),v in zip(blocks,aligned,strict=True)),())
    return xm.sem_apply(spans,op)
