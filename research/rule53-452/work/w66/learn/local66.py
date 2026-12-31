"""Rule53 assertion head. No corpus access or mutable state at inference."""
import math
if __package__=='spanver':
    from . import claim66
else:
    from judgment import claim66
# Selected dimensions: size, numbers, literal support, local novelty and order.
LEX=(1,3,4,5,6,12,13,15,16,17,18,21,22,23,24,25,26,27,29,31,38,39,40,56,57,60,62)
NEURAL=(0,1,2,5,7,10,12,15,17,18,19,20,22,25,27)
DIRECT=('number','temporal','entity','contradiction','omission','scope')
def nli(logits):
    values=[]
    for v in logits:
        a,b,c=v
        e=[math.exp(x-max(v))for x in v]
        values.append([x/sum(e)for x in e]+[b-a,c-a])
    cols=list(zip(*values))
    return sum(values,[])+[sum(v)/3 for v in cols]+[min(v)for v in cols]+[max(v)for v in cols]
def vector(rows,use_nli=False):
    source=[list(lex)+(nli(net)if use_nli else [])for l,r,lex,net in rows]
    subset=LEX+(tuple(69+i for i in NEURAL)if use_nli else ())
    parts=source[1:]
    bydim=[[f[j]for f in parts]for j in subset]
    avg=[sum(t)/len(parts)for t in bydim];hi=[max(t)for t in bydim];lo=[min(t)for t in bydim]
    answer=source[0]+avg+hi+lo
    local=[f+[f[j]-x for j,x in zip(subset,avg)]+[f[j]-x for j,x in zip(subset,hi)]for f in parts]
    return answer,local
def probability(model,v):
    mean,scale,coeff,bias=model
    assert len(mean)==len(scale)==len(coeff)==len(v)
    u=bias+math.fsum(w*max(-5.,min(5.,(x-m)/s))for x,m,s,w in zip(v,mean,scale,coeff))
    return 1/(1+math.exp(max(-60.,min(60.,-u))))
def predict(heads,features):
    x,ys=features
    return (probability(heads[0],x),probability(heads[1],x),[probability(heads[2],y)for y in ys])
def protect(base,exact):
    return exact or bool(base)and all(x.get('risk',0)>=.94 and x.get('type')in DIRECT for x in base)
def fraction(left,right,spans):
    n=0;j=left
    for s in sorted(spans,key=lambda t:t['start']):
        l=max(j,s['start']);r=min(right,s['end'])
        if l<=r:n+=r-l+1;j=r+1
    return n/(right-left+1)
def cover(rows,base):
    return [fraction(l,r,base)for l,r,lex,net in rows]
def point(scores,b,cs,has):
    p,w,r=scores
    s=[(1-b)*x+b*y for x,y in zip(r,cs[1:])]
    return (1-b)*p+b*int(has),(1-b)*w+b*cs[0],s
def focus(s,mode,has):
    if not mode and has:return None
    i=max(range(len(s)),key=s.__getitem__)
    if mode in (0,1):return [(i,i)]
    threshold=.75*s[i]
    ids=[j for j,v in enumerate(s)if v>=threshold]
    if mode==2:return [(ids[0],ids[-1])]
    bands=[]
    for j in ids:
        if s[j]<.32:continue
        if bands and j==bands[-1][1]+1:bands[-1]=(bands[-1][0],j)
        else:bands.append((j,j))
    return bands or [(i,i)]
def regions(rows,base,values,t,h,mode):
    p,w,s=values
    if p<t:return []
    if len(s)==1 or w>=h:return [(0,len(s)-1)]
    return focus(s,mode,bool(base))
def span(l,r,prob,base,lex):
    best=-1;typ=None
    for e in base:
        overlap=min(e['end'],r)-max(e['start'],l)+1
        if overlap>0 and overlap>best:typ=e.get('type');best=overlap
    if not typ:typ='number'if any(x[17]>0 for x in lex)else 'unsupported_addition'
    return dict(start=l,end=r,type=typ,risk=round(prob,7),confidence=round(prob,7))
def render(rows,base,values,t,h,mode):
    ranges=regions(rows,base,values,t,h,mode)
    if ranges is None:return base
    p,w,s=values
    out=[]
    for i,j in ranges:
        l,r=rows[i+1][0],rows[j+1][1]
        out.append(span(l,r,(p+max(s[i:j+1]))/2,base,[rec[2]for rec in rows[i+1:j+2]]))
    return out
def run(rows,base,exact,heads,b,t,h,mode,use_nli=False):
    if not rows or protect(base,exact):return base
    scores=predict(heads,vector(rows,use_nli))
    return render(rows,base,point(scores,b,cover(rows,base),bool(base)),t,h,mode)
def portable(a,d,base,exact,heads,b,t,h,mode):
    if protect(base,exact):return base
    rows=[[l,r,v,()]for (l,r),claim,evidence,v in claim66.layers(a,d)]
    return run(rows,base,exact,heads,b,t,h,mode)
