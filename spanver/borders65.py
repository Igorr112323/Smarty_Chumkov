"""Within-answer geometry. Only public numeric signals from the same observation."""
import math
def length(t):
    return t[1]+1-t[0]
def common(x,y):
    return max(0,min(x[1],y[1])+1-max(x[0],y[0]))
def rel(x,y):
    c=common(x,y)
    a,b=length(x),length(y)
    return c/(a+b-c),c/a,c/b,float(x==y)
def high(seq,control):
    i,j,_=max(seq,key=lambda r:r[2],default=(*control,0.))
    return int(i),int(j)
def positions(answer,xx,items,sents):
    output=[]
    def add(t):
        l,h=map(int,t)
        if len(output)==32 or l>h or (l,h) in output:return
        if not 0<=l<=h<len(answer):raise ValueError('interval')
        if answer[l:h+1].strip():output.append((l,h))
    first=high(items,xx)
    peak=high(sents,xx)
    add(xx);add((0,len(answer)-1));add(first);add(peak)
    for y in (first,peak):
        add((min(y[0],xx[0]),max(y[1],xx[1])))
        add((max(y[0],xx[0]),min(y[1],xx[1])))
    order=sorted(range(len(sents)),key=lambda j:-sents[j][2])
    for j in order:add(sents[j][:2])
    for j in order:
        l,h,_=sents[j]
        if j:add((sents[j-1][0],h))
        if j+1<len(sents):add((l,sents[j+1][1]))
        add((0,h));add((l,len(answer)-1))
    return tuple(output)
def mean(data):
    return math.fsum(data)/len(data) if data else 0.
def summary(rows,t):
    selected=[v for l,h,v in rows if l<=t[1] and t[0]<=h]
    other=[v for l,h,v in rows if l>t[1] or h<t[0]]
    inside=mean(selected)
    share=math.fsum(selected)/max(1.e-6,math.fsum(selected)+math.fsum(other))
    return inside,inside-mean(other),max(selected,default=0.),max(other,default=0.),share
def latent(xx,rec,model,spans):
    if 'xx' in model:
        rank,head=model['xx']
    else:
        rank,heads=model['locator'][1];head=heads[1]
    logits=xx.logits(rec,rank,head)
    layout=[row[0]for row in rec[3]]
    matrix=xx._risk_matrix(rec,[(t,)for t in spans])
    return [xx._expected(logits,layout,v,matrix)for v in (-1.,1.)]
def describe(answer,prior,g,scores,view,rec,model,xx):
    coords,contrast=rec[:2]
    if not coords or len(contrast)!=len(coords):raise ValueError('empty observation')
    (p,w,m),items=scores
    sents=[(l,h,view.wu(s))for l,h,s in view.sentences]
    spans=positions(answer,prior,items,sents)
    law=latent(xx,rec,model,spans)
    whole=(0,len(answer)-1)
    left=high(items,prior);right=high(sents,prior)
    n=len(coords)
    signals=[t[2]for t in sents]
    anchor=max(signals,default=0.)
    risks=[t[2]for t in items]
    cross=(p,w,m,w/max(.0001,p),max(-1.,min(1.,g-.7)),length(prior)/len(answer),
           math.log1p(len(answer)),math.log1p(len(sents)),anchor,anchor-mean(signals),
           max(risks,default=0.)-mean(risks),view.wu(answer))
    result=[]
    for i,t in enumerate(spans):
        l,h=t
        fraction=length(t)/len(answer)
        active=[j for j,(a,b) in enumerate(coords) if l<=a<=h or l<=b<=h]
        part=len(active)/n
        center=(l+h+1)/(2*len(answer))
        features=[fraction,part,math.sqrt(fraction),fraction*fraction,center,abs(center-.5),
                  float(l==0),float(h==whole[1]),float(t==whole),
                  *rel(t,prior),*rel(t,left),*rel(t,right),*law[0][i][:3],*law[1][i][:3],
                  *summary(items,t),*summary(sents,t)]
        features.extend(fraction*y for y in cross)
        features.extend(float(t==whole)*y for y in cross)
        for j in (0,1,2,4,5,7,8,9,13,16):
            z=math.fsum(contrast[k][j]for k in active)
            total=math.fsum(row[j]for row in contrast)
            u=z/max(1,len(active));v=(total-z)/max(1,n-len(active))
            features.extend((u,u-v,z/max(1.,total)))
        if len(features)!=91:raise ValueError('schema')
        result.append(tuple(round(float(x),9)for x in features))
    return spans,tuple(result)
def infer(rows,model):
    scale=model['scale']
    norm=model['norm']
    center=tuple(mean(col)for col in zip(*rows,strict=True))
    if len(center)!=len(norm):raise ValueError('width')
    design=[tuple(max(-4.,min(4.,(v-c)*(b/scale)))for v,c,b in zip(row,center,norm,strict=True))for row in rows]
    out=[]
    for head in model['coefs']:
        def compute(x):return tuple(math.fsum(v*(a/scale)for v,a in zip(x,row,strict=True))for row in head)
        out.append(tuple(compute(x)for x in design))
    return tuple(out)
