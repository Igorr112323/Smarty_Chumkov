"""Conditional localization in supervised positive responses."""
import math
import ground63 as base
import monotone63 as mon

def intervals(a,b,bounds):
    coords=b['coords']
    candidates={}
    groups=[]
    prev=None
    for idx,(l,r,begin,end,blocked) in enumerate(bounds):
        if blocked:
            prev=None
            continue
        candidates[l,r]=1
        if prev is not None:
            candidates[prev,r]=2
            groups[-1][1]=r
        else:groups.append([l,r])
        prev=l
        cut=[l]
        for i in range(l,r-1):
            if a[coords[i][1]] in ',;:':cut.append(i+1)
        cut.append(r)
        for j,start in enumerate(cut[:-1]):
            for finish in cut[j+1:j+3]:
                if finish-start>=4:candidates.setdefault((start,finish),3)
    for l,r in groups:candidates[l,r]=0
    pool=sorted(candidates)
    return pool,[(coords[l][0],coords[r-1][1]) for l,r in pool],[candidates[z] for z in pool],groups

def design(a,b,theta):
    tok=base.channels(b['lm'],theta)
    memo={}
    bounds,broad,units=mon.design(a,b,tok,True,memo)
    rows=[base._norm(a[l:r+1],memo) for l,r in b['coords']]
    keys,coords,kind,groups=intervals(a,b,bounds)
    n=len(rows)
    local_d=[mon.score(x,'D') if not y[4] else 0. for x,y in zip(units,bounds)]
    full_score=(mon.score(broad,'D'),mon.score(broad,'K'),mon.score(broad,'V'))
    u=full_score+(.7*full_score[0]+.3*max(local_d),)
    den=len(units)
    prop=(math.log1p(n),math.log1p(den),math.log1p(len(keys)),sum(k>0. for k in local_d)/den,
          max(r-l for l,r,*_ in bounds)/n, sum(a[l:h+1].endswith(':') for _,_,l,h,_ in bounds)/den)
    for j in list(range(10))+[33,34,35,37,39,44,49,56,62]:
        vals=[x[j] for x in units]
        prop+=(min(vals),max(vals),sum(vals)/den,max(vals)-min(vals),vals[0],vals[-1])
    unit_map={(l,r):x for (l,r,*_),x in zip(bounds,units)}
    matrix=[]
    def group_score(group):
        l,r=group
        v=sum((y-x)*z for (x,y,*_),z in zip(bounds,local_d) if l<=x and y<=r)
        return v,r-l,-l
    largest=max(groups,key=group_score) if groups else None
    wide=None
    for i,((l,r),(begin,end)) in enumerate(zip(keys,coords)):
        if largest and largest[0]==l and largest[1]==r:wide=i
        x=unit_map.get((l,r))
        if x is None:x=mon.summary(a[begin:end+1],rows[l:r],b['lm'][l:r],tok[l:r],b['lm'][0][0])
        fraction=(r-l)/n
        structure=(l/n,r/n,fraction,int(l==0),int(r==n),int((l,r) in unit_map),int(kind[i]==0),
                   int(kind[i]==2),int(kind[i]==3),math.log1p(r-l),min(r-l,16)/16,float(r-l<=3),
                   float(a[end] in '.,;:!?'),float(a[begin].isupper()),float(a[begin]=='*'),float(a[begin].isdigit()),
                   mon.score(x,'D'),mon.score(x,'K'),mon.score(x,'V'))
        matrix.append(x+structure+tuple((v-t)*fraction for v,t in zip(x[:10],broad[:10])))
    if keys:assert wide is not None
    return dict(block=base._fixed(broad+prop),candidates=matrix,spans=coords,wide=wide,score=u,
                chars=b['coords'][-1][1]-b['coords'][0][0]+1),tok
def logits(model,features):
    mu,inv,w=model
    val=[]
    for x in features:
        val.append(sum(a*max(-4.,min(4.,(z-m)*scale)) for a,z,m,scale in zip(w,x,mu,inv)))
    if not val:return []
    peak=max(val)
    exp=[math.exp(v-peak) for v in val]
    norm=sum(exp)
    return [v/norm for v in exp]
def utility(spans,probs,total):
    if not spans:return (None,)*3
    ranked=sorted(range(len(spans)),key=lambda i:(-probs[i],spans[i][0],spans[i][1]))
    best=ranked[:24]
    weight=sum(probs[i] for i in best)
    subset=[(spans[i][0],spans[i][1],spans[i][1]+1-spans[i][0],probs[i]/weight) for i in best]
    proposals=[]
    for i,(l,r) in enumerate(spans):
        length=r-l+1
        v=w=0.
        for x,y,n,p in subset:
            inter=max(0,min(y,r)-max(l,x)+1)
            v+=p*((3*inter>=n+length)+2*inter/(n+length))
            w+=p*(2*inter>=n)
        proposals.append((v,v+w-.4*length/total))
    def best_for(j):
        return max(ranked,key=lambda i:proposals[i][j])
    return (ranked[0],best_for(0),best_for(1))
def predict(d,model):
    if not d['spans']:return None
    likelihood=logits(model['rank'],d['candidates'])
    results=utility(d['spans'],likelihood,d['chars'])
    fn=model.get('E')
    e=base.forest(fn,d['block'])[0] if fn else 0.
    ln=model.get('L')
    l=base.linear(ln,d['block'])[0] if ln else 0.
    return (d['score'],(l,e,.5*(l+e)),d['spans'][d['wide']],tuple(d['spans'][j] for j in results))
def decide(p,recipe):
    if p is None:return ()
    key,a,m,b,mode=recipe
    u,f,wide,local=p
    if u['DKVP'.index(key)]<a:return ()
    return (wide if f['LEJ'.index(m)]>=b else local[mode],)

