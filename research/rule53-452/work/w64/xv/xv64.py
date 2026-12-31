"""XV. Document-conditioned lexical residuals, learned on frequent text only."""
import hashlib,math,re
from . import xp64 as xp,xm64 as xm
GATES=xp.GATES
CUTS=xp.CUTS
MODES=((0,0.),)+tuple((i,v) for i in range(1,5) for v in (.5,1.))
_WORD=re.compile(r'[а-яё]{1,20}')
_BREAK=re.compile(r'(?:\s+|^)(?:[0-9]{1,2}[.)]\s+|[•*–—-]\s+|(?:и\s+)?(?:также|кроме\s+того|помимо\s+этого|однако|таким\s+образом|вместе\s+с\s+тем|следовательно|поэтому|значит|более\s+того|при\s+этом|в\s+то\s+же\s+время|но|зато|поскольку|вдобавок|например|отсюда|сверх\s+того)\b)|;\s*',re.I)
def _key(root):return hashlib.sha256(root.encode()).hexdigest()[:16]
def _doc(document):
    cache={};known=set();edges=set()
    for loc,units in xm.cost.base._segments(xm.clean_document(document)):
        for l,r in units:
            prev=None
            for j in range(l,r):
                t=xm.cost.base._norm(loc[j][2],cache)
                known.add(t[1])
                if prev is not None:edges.add((prev,t[1]))
                prev=t[1]
    return known,edges
def _examples(pair,events,known,edges):
    b,words=pair
    starts={l for l,*_ in b['bounds']}
    grouped={}
    n=len(words)
    vocab=set()
    absent=[w[1] not in known for w in words]
    def lack(l,h):
        selected=[j for j in range(l,h) if words[j][3]]
        return sum(absent[j] for j in selected)/max(1,len(selected))
    for j,t in enumerate(words):
        key=t[1]
        if t[4] or not _WORD.fullmatch(key) or t[5] and j not in starts:continue
        if not t[5]:vocab.add(key)
        gap=False
        for k in range(max(0,j-2),min(n,j+3)):
            if j==k or not words[k][3]:continue
            if absent[k]:
                gap=True;break
            if not absent[j] and abs(j-k)==1 and (words[min(j,k)][1],words[max(j,k)][1]) not in edges:
                gap=True;break
        change=lack(j+1,min(n,j+5))-lack(max(0,j-4),j)
        grouped.setdefault(key,[]).append((j,absent[j],gap,change))
    rows=[]
    for key,hits in grouped.items():
        pos,miss,breaks,diff=zip(*hits)
        rows.append((_key(key),pos,(1.,xm._mean(miss),.75*xm._mean(breaks),.75*xm._mean(diff))))
    return rows,tuple(sorted(vocab)),tuple(absent)
def prep64(doc,answer):
    blocks,op=xm.prep64(doc,answer)
    known,edges=_doc(doc)
    return blocks,op,[_examples(pair,ev,known,edges) for pair,ev in blocks]
def _encode(data,table,form):
    active=[(table[k],positions,features) for k,positions,features in data[0] if k in table]
    norm=min(1.,math.sqrt(16./max(1,len(active))))
    size=1 if not form else 4
    return [(positions,ix*size,tuple(round(v*4096.*norm*factor) for v in row[:size])) for (ix,factor),positions,row in active]
def _base(r):return max(-3.,min(3.,9.*(r-.70)-.55))
def _interaction(r):return max(-1.,min(1.,_base(r)))
def _evaluate(data,head,r,form):
    table,net,dim=head
    active=_encode(data,table,form)
    influence={}
    sums=[0,0,0]
    v=_interaction(r)
    for positions,ix,t in active:
        part=[0,0,0]
        for off,b in enumerate(t,ix):
            q=round(v*b)
            part[0]+=b*net[0][off]+q*net[0][dim+off]
            part[1]+=b*net[1][off]+q*net[1][dim+off]
            part[2]+=b*net[2][off]
        for j in range(3):sums[j]+=part[j]
        weight=(part[0]+part[1])/(2.*4096.*1024.*len(positions))
        for j in positions:influence[j]=weight
    e,t,w=(z/(4096.*1024.) for z in sums)
    return e,t,w,influence
def _gate(r,e,t):
    mean=(e+t)*.5
    options=(0.,e,mean,mean if e*t>0 else 0.,min(0.,mean))
    return tuple(r+amount*max(-.16,min(.16,options[k]/9.)) for k,amount in MODES)
def _clauses(answer,block,events):
    coords=block['coords']
    units=[(l,r) for l,r,t,k in events if r>=l] or [(u,v) for _,_,u,v,_ in block['bounds']]
    out=[]
    processed=0
    for l,r in units:
        positions=[i for i,(a,b) in enumerate(coords) if i>=processed and b>=l and a<=r]
        if not positions:continue
        left,right=positions[0],positions[-1]+1
        processed=right
        for m in _BREAK.finditer(answer,l,r+1):
            x=m.start()
            if answer[x]==';':x=m.end()
            while x<=r and answer[x].isspace():x+=1
            k=next((i for i in range(left,right) if coords[i][0]>=x),right)
            if k-left>=4 and right-k>=4:
                out.append((left,k,l,coords[k-1][1]))
                left,l=k,coords[k][0]
        out.append((left,right,l,r))
    if len(out)<=16:return out
    n=len(out)
    return [(out[lo][0],out[hi][1],out[lo][2],out[hi][3]) for lo,hi in ((n*j//16,n*(j+1)//16-1) for j in range(16))]
def _features(answer,pair,events,model,data):
    b,words=pair
    sample=xm.sample64(answer,pair,events,model)
    bounds,m,rates,local,laws,ev,scale,extra=sample[0]
    items=[]
    for start,end,l,r in _clauses(answer,b,events):
        value=sum(max(0,min(y,end)-max(start,x))*v for (x,y,*_),v in zip(bounds,local))/(end-start)
        keep=[i for i in range(start,end) if words[i][3] or words[i][4]]
        missing=sum(data[2][i] for i in keep)/max(1,len(keep))
        items.append((start,end,l,r,2.*value+1.5*missing))
    return sample,(data,tuple(items))
def _region(state,parts,support):
    if len(parts)<2:return (),-math.inf
    mass=[0.];count=[0]
    for a,b,l,h,q in parts:
        value=q+math.fsum(support.get(j,0.) for j in range(a,b))
        mass.append(mass[-1]+(b-a)*value)
        count.append(count[-1]+b-a)
    best=-math.inf;choice=()
    for i,(_,_,left,_,_) in enumerate(parts):
        for j in range(i+1,len(parts)+1):
            n=count[j]-count[i];other=count[-1]-n
            if other<=0:continue
            v=mass[j]-mass[i]
            strength=(v/n-(mass[-1]-v)/other)*min(1.,math.sqrt(min(n,other)/5.))
            if strength>best:
                best=strength
                choice=((left,parts[j-1][3]),)
    if not choice:return (),best
    return tuple(xm.proof.agree(choice,state[1],state[5],2)),best
def _fixed(sample,model,parts):
    state,r,x=sample
    on=tuple(xm.cost.action(state,1,1,True))
    if not on:return (on,)*3,0.,((),-math.inf),()
    old=xm._logit(x,model['whole'])
    value=.5*(old+xp._eval(x,model['forest']['W']))
    whole=xm._whole(state)
    def pick(w):return xp._new(sample,model,whole,w,(7,))[0]
    return (on,pick(old),pick(value)),value,_region(state,parts,{}),whole
def _all(sample,parts,model,previous,w,influence):
    base,q,plain,whole=previous
    if not base[0]:return (base[0],)*10
    def pick(h):return xp._new(sample,model,whole,h,(7,))[0]
    def locate(region,score,margin,fallback):
        option,gap=region
        return option if option and score<=gap-margin else fallback
    step=pick(q+w)
    extra=_region(sample[0],parts,influence)
    return (*base,pick(q+.5*w),step,*(locate(v,q,k,base[-1]) for v in (plain,extra) for k in (.5,1.5)),
                locate(extra,q+w,1.5,step))
def profile64(sample,features,model):
    data,parts=features
    gates=xm.gate64(sample,model)
    off=tuple(xm.cost.action(sample[0],1,1,False))
    before=_fixed(sample,model,parts)
    def make(form,head):
        e,t,w,inf=_evaluate(data,head,sample[1],form)
        return tuple(_gate(gates[j],e,t) for j in GATES),off,_all(sample,parts,model,before,w,inf)
    return tuple(make(j,h) for j,h in enumerate(model['lex']))
def generate64(answer,storage,model):
    blocks,op,info=storage
    return [profile64(*_features(answer,pair,ev,model,z),model) for (pair,ev),z in zip(blocks,info,strict=True)],op
def decide64(profiles,op,recipe):
    j,*rest=recipe
    return xp.decide64([line[j] for line in profiles],op,rest)
def _action(sample,features,model):
    form,g,ix,cut,mode=model['recipe']
    state,r,x=sample
    if g:
        key,amount=xm.RANGES[g]
        r+=amount*xm._delta(key,{k:xm._logit(x,model['heads'][k]) for k in xm.needed(g,0)})
    data,parts=features
    if ix or mode>=3:
        e,t,w,inf=_evaluate(data,model['lex'][form],sample[1],form)
        if ix:r=_gate(r,e,t)[ix]
    flag=r>=cut
    on=tuple(xm.cost.action(state,1,1,flag))
    if not flag or not on or not mode:return on
    base=_fixed(sample,model,parts)
    return base[0][mode] if mode<3 else _all(sample,parts,model,base,w,inf)[mode]
def infer64(doc,answer,model):
    if len(doc)>65536 or len(answer)>4096:raise ValueError('Shared E2 long path required')
    blocks,op,info=prep64(doc,answer)
    if op[0]=='clear':return ()
    out=sum((_action(*_features(answer,pair,ev,model,v),model) for (pair,ev),v in zip(blocks,info,strict=True)),())
    return xm.sem_apply(out,op)
