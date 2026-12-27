"""AD. Conditional differences of two structured rewards."""
import proof63 as ctl
import reach63 as q
import ground63 as base
import dual63 as du
import math
def parts(row,groups):
    s,t=row
    return any(l<=s<=r or l<=t<=r for l,r in groups)
def scope(bounds,zones,rows,b,local,e):
    if not zones:return 0,0,0,0,0
    named=unseen=hit=0
    for (start,stop),w,line in zip(b['coords'],rows,b['lm']):
        if parts((start,stop),zones) and not line[5]:
            unseen+=w[3]
            named+=w[4] or w[5]
    strength=max([k for x,y,c,k in e if c and c!='=' and any(x<=r and l<=y for l,r in zones)]+[0])
    worst=max([x for (_,_,p,t,_),x in zip(bounds,local) if any(p<=r and l<=t for l,r in zones)]+[0])
    length=sum(r+1-l for l,r in zones)
    return min(unseen,1),strength,min(named,1),worst,length
def variants(bounds,m,v,e,b,rows):
    off=ctl.agree((),m,e,0)
    basic=base.offsets(bounds,q.options(bounds,v,.2,m)[3])
    on=ctl.agree(basic,m,e,0)
    if not on or m[1]:return off,on,[]
    zones=[((l,r),) for _,_,l,r,direct in bounds if not direct]
    zones.extend(((l,r),) for l,r,tag,k in e if tag!='=')
    if m[0]:
        limited=[]
        for u,t in basic:
            windows=[(max(u,l),min(t,r)) for l,r,tag,k in e if l<=t and r>=u and tag!='=']
            if windows:limited.append((windows[0][0],windows[-1][-1]))
        zones.append(tuple(limited))
    choices={}
    for z in zones:
        u=ctl.agree(z,m,e,0)
        if u and u!=on and u!=off and u not in choices:
            choices[u]=scope(bounds,u,rows,b,v,e)
    return off,on,sorted(choices,key=lambda u:(choices[u],-u[0][0]),reverse=True)[:8]
def group_features(x,feat,n):
    ct=len(x)
    if not ct:return (0.,)*(1+4*len(feat[0]))
    result=[ct/n]
    for col in zip(*(feat[i] for i in x)):
        result.extend((min(col),max(col),math.fsum(col)/ct,math.fsum(col)/(ct+4)))
    return tuple(result)
def vector(zones,b,feat,events):
    n=len(feat)
    mask=[parts(k,zones) for k in b['coords']]
    within=[i for i,j in enumerate(mask) if j]
    outer=[i for i,j in enumerate(mask) if not j]
    inside=group_features(within,feat,n)
    outside=group_features(outer,feat,n)
    special=[]
    for relation in (0,1,2,3):
        xs=[(l,r) for l,r,t,k in events if (0 if t=='=' else 1 if not t else 2 if k<=1 else 3)==relation]
        overlap=sum(max(0,min(r,q)+1-max(l,p)) for l,r in xs for p,q in zones)
        special.extend((overlap/max(1,sum(r+1-l for l,r in xs)),overlap/max(1,sum(r+1-l for l,r in zones))))
    l=within[0] if within else 0
    r=within[-1] if within else n-1
    at=[(l,n-1-r),(l/max(n,1),(n-1-r)/n),(not l,r==n-1)]
    scale=math.log1p(n)
    return (scale,math.log1p(len(within)),len(zones),*special,*(j for a in at for j in a),
        *inside,*outside,*(u-v for u,v in zip(inside,outside)))
def state(a,b,rows,e,model):
    (bounds,m,rates,v,loc,adjustment,_),ch=ctl.inputs(a,b,rows,e,model)
    off,on,groups=variants(bounds,m,v,e,b,rows)
    alternatives=[]
    if groups:
        ratio=du.ratio(b['lm'],model['conditional'])
        local=[v[j] for j,(l,r,*_) in enumerate(bounds) for i in range(l,r)]
        feat=[(int(w[3]),int(w[4]),int(w[5]),int(not line[5]),int(not line[6]),int(w[3] and not line[5]),
            int(w[4] and not line[5]),int(w[5] and not line[5]),min(4,line[5]),*u,k,t)
            for w,line,u,k,t in zip(rows,b['lm'],ch,local,ratio)]
        assert len(feat)==len(rows)
        ref=vector(on,b,feat,e)
        glob=(len(bounds),math.log1p(b['lm'][0][0]),len(e),len(m[3]),len(m[4]),len(m[5]),m[0],*rates,*ref)
        for zone in groups:
            z=vector(zone,b,feat,e)
            alternatives.append((zone,base._fixed((*glob,*z,*(u-s for u,s in zip(z,ref))))))
    return (off,on,rates,alternatives),ch
def apply(item,model):
    off,on,rates,options=item
    return off,on,rates,[(z,base.forest(model['first'],x),base.forest(model['second'],x)) for z,x in options]
def rank(state,w,h):
    best=-9999.
    coords=state[1]
    for prop,u,v in state[3]:
        z=(1.-w)*((1.-h)*u[0]+h*u[1])+w*((1.-h)*v[0]+h*v[1])
        if z>best:best=z;coords=prop
    return coords,best
def decide(state,recipe):
    j,c,w,h,gap=recipe
    if state[2][j]<c:return state[0]
    coords,best=rank(state,w,h)
    return coords if best>=gap else state[1]
