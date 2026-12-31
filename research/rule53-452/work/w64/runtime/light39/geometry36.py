"""One fused pass over original coordinates, under strict layout guards."""
import math
def _expected36(scores,whole,bias,rec,spans,fallback):
    coords,_,latent,_=rec
    n=len(coords)
    if (not n or not scores or len(scores)!=len(latent) or len(whole)!=len(scores)
        or any(l>r or j and coords[j-1][1]>=l for j,(l,r)in enumerate(coords))
        or any(not 0<=i<j<=n or x!=coords[i][0] or y!=coords[j-1][1] for i,j,x,y in latent)
        or any(l>r for item in spans for l,r in item)):
        return fallback()
    values=[x+(bias if flag else 0.)for x,flag in zip(scores,whole)]
    peak=max(values)
    weights=[math.exp(x-peak)for x in values]
    den=math.fsum(weights)
    left={p[0]:i for i,p in enumerate(coords)}
    right={p[1]:i+1 for i,p in enumerate(coords)}
    rows=[(i,j,x,y,y-x+1,w) for (i,j,x,y),w in zip(latent,weights)]
    out=[]
    for item in spans:
        if len(item)!=1:
            out.append((0.,0.,0.,0.))
            continue
        l,h=item[0]
        if l in left and h in right:
            a,b=left[l],right[h]
        else:
            selected=[i for i,(x,y)in enumerate(coords)if l<=x<=h or l<=y<=h]
            a=selected[0]if selected else 0
            b=a+len(selected)
        width=h-l+1
        mark=[]
        dice=[]
        cover=[]
        for i,j,x,y,size,p in rows:
            if x>h or y<l:continue
            overlap=(y if y<h else h)-(x if x>l else l)+1
            if 3*overlap>=size+width:mark.append(p)
            if 2*overlap>=size:cover.append(p)
            units=(j if j<b else b)-(i if i>a else a)
            if units>0:dice.append(p*(2.*units/(j-i+b-a)))
        out.append((math.fsum(mark)/den,math.fsum(dice)/den,math.fsum(cover)/den,(b-a)/n))
    return tuple(out)
def ratio(lm,pair):
    u,v=pair
    logs=[]
    exp=math.exp
    log=math.log
    memo=[{} for _ in range(5)]
    for row in lm:
        p=q=1/65536
        r=s=1.
        for i in range(5):
            k=row[i]
            if not k:continue
            group=memo[i]
            weights=group.get(k)
            if weights is None:
                weights=group[k]=(exp(u[i]+u[i+5]/(1+k)),exp(v[i]+v[i+5]/(1+k)))
            a,b=weights
            r+=a
            s+=b
            p+=a*row[i+5]/k
            q+=b*row[i+5]/k
        logs.append((log(q)-log(s))-(log(p)-log(r)))
    return logs
