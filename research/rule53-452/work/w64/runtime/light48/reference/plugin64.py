"""Public XGP-196 interface. The implementation is assembled into product.py."""
def infer64(doc,answer,model):
    from .product import _linked_plugin64
    return _linked_plugin64().infer64(doc,answer,model)
def infer_channels64(doc,answer,model):
    from .product import _linked_plugin64
    return _linked_plugin64().infer_channels64(doc,answer,model)

def _xx_factory64(ground,agree,clean_document):
    import math,re
    from types import SimpleNamespace as _NS
    BROAD=(-1.,0.,1.)
    UTILITY=((.15,.15),(1.,.30),(2.,.50))
    PENALTY=(0.,.15,.35,.60)
    BONUS=(0.,.045,.12)
    _PUNCT=re.compile(r'[,;:—–](?:["»)]*)$')
    def _average(seq):
        return math.fsum(seq)/len(seq) if seq else 0.
    def _support(doc):
        cache={}
        words=[ground._norm(m.group(),cache) for m in ground._TOK.finditer(doc)]
        exact=set()
        stems={}
        prefixes=set()
        adjacent=set()
        skip=set()
        prev=[]
        for raw,key,*_ in words:
            exact.add(raw)
            stems[key]=stems.get(key,0)+1
            if len(key)>=4:prefixes.add(key[:4])
            if prev:adjacent.add((prev[-1],key))
            skip.update((earlier,key) for earlier in prev)
            prev.append(key)
            if len(prev)>6:prev.pop(0)
        return exact,stems,prefixes,adjacent,skip
    def contrasts(words,document):
        """Symmetric context only. No end markers, punctuation classes or absolute coordinates."""
        exact,stems,prefixes,adjacent,skip=document
        n=len(words)
        repeats={}
        for _,root,*_ in words:repeats[root]=repeats.get(root,0)+1
        values=[]
        for i,(form,key,_,content,number,_) in enumerate(words):
            count=stems.get(key,0)
            new=float(not count)
            part=float(len(key)>=4 and key[:4] not in prefixes)
            exact_miss=float(form not in exact)
            edges=[];links=[];important=[]
            for j in range(max(0,i-3),min(n,i+4)):
                if i==j:continue
                pair=(words[min(i,j)][1],words[max(i,j)][1])
                m=float(pair not in skip)
                if abs(i-j)==1:edges.append(float(pair not in adjacent))
                links.append(m)
                if words[j][3]:important.append(m)
            near=_average(edges);window=_average(links)
            one=1./(1.+count)
            values.append((new,exact_miss,part,one,new*content,new*number,near,window,
                      _average(important),content*one,content*near,content*window,float(content),float(number),
                      min(1.,len(form)*.1),1./repeats[key],new*min(1.,len(form)*.1),float(count==1)))
        cols=(0,1,2,3,4,6,7,8)
        prefix=[[0.]*len(cols)]
        for row in values:prefix.append([prefix[-1][k]+row[j] for k,j in enumerate(cols)])
        result=[]
        for i,row in enumerate(values):
            f=list(row)
            for r in (1,3,7):
                x=max(i-r,0);y=min(i+r+1,n)
                f.extend((v-u)/(y-x) for u,v in zip(prefix[x],prefix[y]))
            result.append(tuple(f))
        return result
    def _layout(a,b):
        loc=b['coords'];n=len(loc)
        strength={0:1.,n:1.}
        for _,y,*_ in b['bounds']:strength[y]=1.
        for i in range(1,n):
            if i in strength:continue
            text=a[loc[i-1][0]:loc[i-1][1]+1]
            nextword=a[loc[i][0]:loc[i][1]+1]
            if _PUNCT.search(text) or nextword in ('—','–','•','-'):strength[i]=.6
        points={0,n}
        points.update((n*j+1)//d for j,d in ((1,3),(1,2),(2,3)))
        candidates=set(strength)-points
        while len(points)<11 and candidates:
            i=max(candidates,key=lambda z:(strength[z],min(abs(z-k) for k in points),-z))
            points.add(i);candidates.remove(i)
        points=sorted(points)
        intervals=[]
        for j,x in enumerate(points):
            for y in points[j+1:]:
                intervals.append((x,y,loc[x][0],loc[y-1][1]))
        assert 1<=len(intervals)<=55
        start=loc[0][0]
        width=loc[-1][1]+1-start
        base=[]
        for x,y,l,h in intervals:
            w=(y-x)/n;v=(h+1-l)/width
            left=strength.get(x,0.);right=strength.get(y,0.)
            whole=x==0 and y==n
            base.append((float(whole),float(x==0),float(y==n),w,v,math.sqrt(w),w*w,
                        math.log1p(y-x)/5.,v-w,x/n,(n-y)/n,left,right,left*right,
                        float(w>=.5),float(w>=.75),min(1.,(y-x)/10.),float(y-x<=3),
                        float(whole)*math.log1p(n)/5.,float(x==0 or y==n)))
        return intervals,base
    def record(a,pair,doc):
        b,words=pair
        intervals,base=_layout(a,b)
        return (b['coords'],contrasts(words,doc),intervals,base)
    def _summaries(trace,intervals):
        n=len(trace)
        total=math.fsum(trace)
        out=[]
        for x,y,l,h in intervals:
            inside=trace[x:y]
            s=math.fsum(inside)
            local=s/len(inside)
            other=(total-s)/(n-len(inside)) if n>len(inside) else local
            prev=trace[max(0,x-3):x];after=trace[y:y+3]
            jump_l=_average(inside[:3])-_average(prev) if prev else 0.
            jump_r=_average(inside[-3:])-_average(after) if after else 0.
            out.append((local,other,local-other,s/n,min(inside),max(inside),jump_l,jump_r,
                        min(jump_l,jump_r),max(jump_l,jump_r),local*math.sqrt(len(inside)/n)))
        return out
    def design(rec,rank):
        loc,x,intervals,shapes=rec
        scores=[math.fsum(w*t for w,t in zip(rank,row,strict=True)) for row in x]
        mean=_average(scores)
        z=[max(-6.,min(6.,t-mean)) for t in scores]
        evidence=_summaries(z,intervals)
        plain=_summaries([.6*r[0]+.4*r[7] for r in x],intervals)
        return [geometry+vec+basic for geometry,vec,basic in zip(shapes,evidence,plain,strict=True)]
    def _dot(row,head):
        mu,scale,w=head
        return math.fsum(max(-3.,min(3.,(v-u)*s))*c for v,u,s,c in zip(row,mu,scale,w,strict=True))
    def logits(rec,rank,head):
        base=math.log(max(1,len(rec[2])-1))
        return [_dot(x,head)-(0. if x[0] else base) for x in design(rec,rank)]
    def _options(state,rec,control):
        ordered=[];outputs=[];seen={}
        def add(z):
            if z not in seen:
                seen[z]=len(outputs);outputs.append(z)
            return seen[z]
        for raw,active in control:
            ordered.append((add(raw),))
        if not state[1][1] and not state[1][2] and any(active and len(raw)==1 for raw,active in control):
            alternatives=[]
            for _,_,l,h in rec[2]:
                z=tuple(agree(((l,h),),state[1],state[4],2))
                if len(z)==1 and z not in alternatives:alternatives.append(z)
            for i,(raw,active) in enumerate(control):
                if active and len(raw)==1:
                    ordered[i]+=tuple(add(z) for z in alternatives if z!=raw)
        return tuple(ordered),tuple(outputs)
    def _risk_matrix(rec,spans):
        coords,_,latent,_=rec
        n=len(coords)
        out=[]
        for item in spans:
            if len(item)!=1:
                out.append(None);continue
            l,h=item[0]
            subset=[i for i,(x,y) in enumerate(coords) if l<=x<=h or l<=y<=h]
            a=subset[0] if subset else 0;b=a+len(subset)
            stats=[]
            for i,j,x,y in latent:
                overlap=max(0,min(y,h)-max(x,l)+1)
                matched=2*overlap>=max(y,h)-min(x,l)+1
                covered=2*overlap>=y-x+1
                dice=2.*max(0,min(j,b)-max(i,a))/(j-i+b-a)
                stats.append((int(matched),dice,int(covered)))
            out.append((tuple(zip(*stats)),(b-a)/n))
        return out
    def _expected(scores,whole,bias,matrix):
        vals=[x+(bias if flag else 0.) for x,flag in zip(scores,whole)]
        peak=max(vals)
        weights=[math.exp(x-peak) for x in vals]
        den=math.fsum(weights)
        def one(item):
            if item is None:return (0.,0.,0.,0.)
            columns,length=item
            j,f,c=(math.fsum(x*y for x,y in zip(weights,col))/den for col in columns)
            return j,f,c,length
        return tuple(one(item) for item in matrix)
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

    def _decision(profile,recipe):
        order,spans,values=profile
        c,a,lam,b,u,p,d=recipe
        ids=order[c]
        pick=ids[0]
        if a<0 or len(ids)==1:return spans[pick]
        gains=values[a,lam,b]
        beta,eta=UTILITY[u]
        gamma=PENALTY[p]
        maximum=-math.inf
        for i in ids:
            j,t,h,w=gains[i]
            score=round(j+beta*t+eta*h-gamma*w+(BONUS[d] if i==ids[0] else 0.),12)
            if score>maximum:maximum=score;pick=i
        return spans[pick]
    def profile(a,pair,state,base,model,context):
        b,words=pair
        intervals,shapes=_layout(a,b)
        rec=(b["coords"],None,intervals,shapes)
        order,spans=_options(state,rec,((base,True),))
        profile=(((),(),order[0]),spans,{})
        if len(order[0])==1:return profile
        if context[1] is None:context[1]=_support(clean_document(context[0]))
        rec=(b["coords"],contrasts(words,context[1]),intervals,shapes)
        whole=[row[0] for row in shapes]
        rank,heads=model["locator"][1]
        scores=logits(rec,rank,heads[1])
        profile[2][1,1,0]=_expected36(scores,whole,BROAD[0],rec,spans,lambda:_expected(scores,whole,BROAD[0],_risk_matrix(rec,spans)))
        return profile
    def predict(a,pair,state,base,model,context):
        return _decision(profile(a,pair,state,base,model,context),(2,1,1,0,1,1,2))
    return _NS(support=_support,record=record,profile=profile,decision=_decision,predict=predict)


import math,re
from collections import Counter,defaultdict
from operator import itemgetter,mul,gt,lt
from itertools import count,repeat
from codecs import utf_16_le_encode
_series36=re.compile(rb'(?=(?=(.{9}))(.{4}(?=(.{5}))(.{3}(?=(.{2}))(.{3}))))',re.S)
_prefix36=itemgetter(slice(None,-1))
_words33=re.compile(r'[a-zа-я\d]+')
def _texts33(text):
    words=[q for q in _words33.findall(text.lower().replace('ё','е')) if q.isalpha()]
    order=words[::2]+words[1::2] if len(words)>=4 else words[::-1]
    return tuple(utf_16_le_encode(' '.join(v))[0][::2] for v in (words,order))
def _mean33(xs):
    return math.fsum(xs)/len(xs) if xs else 0.
def _dev33(x):
    m=_mean33(x)
    return math.sqrt(max(0.,math.fsum(map(mul,x,x))/len(x)-m*m))
def _grams33(raw):
    if not raw:return [((),{}, {})]*3
    data=_series36.findall(b'\0'*9+raw)
    return [(tags,Counter(prefix),Counter(tags))for i in (4,2,0)
        for tags,prefix in ((tuple(map(itemgetter(i+1),data)),map(itemgetter(i),data)),)]
def _transfer33(src,tgt,grams,reverse):
    raw=src[0]
    n=len(tgt)
    log=math.log2
    denom=len(raw)+.5*59
    counts=Counter(raw)
    prob={u:(counts.get(u,0)+.5)/denom for u in set(tgt)}
    initial={u:log(x) for u,x in prob.items()}
    means=[-_mean33(list(map(initial.__getitem__,tgt)))]
    shift=[]
    dev=[]
    width=1
    prev={bytes((u,)):(x,x) for u,x in prob.items()}
    for i,nk in enumerate((6.,3.,1.5)):
        _,a,b=grams[raw][i]
        _,c,d=grams[src[1]][i]
        keys,_,units=grams[tgt][i]
        table={}
        absent={}
        for unit in units:
            context=unit[:-1]
            old=prev[unit[-width:]]
            l=a.get(context,0)
            r=c.get(context,0)
            if not l and not r:
                known=absent.get(old)
                if known is not None:
                    table[unit]=known
                    continue
            x=(b.get(unit,0)+nk*old[0])/(l+nk)
            y=(d.get(unit,0)+nk*old[1])/(r+nk)
            px=log(x)
            table[unit]=(x,y,px-log(y),-px)
            if not l and not r:absent[old]=table[unit]
        rows=list(map(table.__getitem__,keys))
        delta=list(map(itemgetter(2),rows))
        length=list(map(itemgetter(3),rows))
        means.append(_mean33(length))
        shift.append(_mean33(delta))
        dev.append(_dev33(delta))
        width=(3,6,10)[i]
        prev=table
    signs=sum(map(gt,delta,repeat(0.)))/n,sum(map(lt,delta,repeat(0.)))/n
    if reverse:return (*means,*shift,*dev,*signs)
    factors={k:log(v[0]/prob[k[-1]]) for k,v in table.items()}
    gain=list(map(factors.__getitem__,keys))
    return (*means,*shift,*dev,_dev33(gain),_dev33(length),*signs,
            _mean33(list(map(abs,delta))),sum(map(gt,gain,repeat(1.)))/n),length
def _previous36(seq):return map(next,map(defaultdict(count).__getitem__,seq))
def _self33(raw,gm):
    log=math.log2
    p=[(v+.5)/(i+.5*59)for i,v in enumerate(_previous36(raw))]
    means=[-_mean33(list(map(log,p)))]
    for (keys,_,_),nk in zip(gm,(6.,3.,1.5)):
        den=_previous36(map(_prefix36,keys))
        num=_previous36(keys)
        p=[(c+nk*x)/(d+nk)for c,x,d in zip(num,p,den)]
        means.append(-math.fsum(map(log,p))/len(p))
    return means,[-log(x)for x in p]
def evidence33(doc,answer,clean_document):
    source=_texts33(clean_document(doc))
    reply=_texts33(answer)
    if not source[0] or not reply[0]:return (0.,)*16,(0.,)*24
    grams={t:_grams33(t) for t in dict.fromkeys(source+reply)}
    direct,real=_transfer33(source,reply[0],grams,False)
    reverse=_transfer33(reply,source[0],grams,True)
    own,sequential=_self33(reply[0],grams[reply[0]])
    diff=[x-y for x,y in zip(sequential,real)]
    extra=(*reverse,*own,direct[3]-reverse[3],direct[6]-reverse[6],direct[9]-reverse[9],
           _mean33(diff),_dev33(diff),sum(map(gt,diff,repeat(0.)))/len(diff),
           _mean33(list(map(max,repeat(0.,len(diff)),diff))),_mean33([max(0.,-x)for x in diff]))
    return direct,extra
def _clip33(x,limit):return max(-limit,min(limit,x))
def vector33(coding,g,w):
    first,extra=coding
    link=(first[3],first[6],first[12]-first[13],extra[11],extra[19],extra[21])
    m=_clip33(5.*(g-.70),1.)
    vals=[*first,*extra]
    vals.extend(m*x for x in link)
    vals.extend((w-.5)*x for x in link)
    return tuple(round(v*4096.) for v in vals)
def _offset33(x,s,head):
    mu,scale,plus,minus=head
    values=tuple(_clip33((v-u)*r,3.) for v,u,r in zip(x,mu,scale,strict=True))+(1.,)
    weights=plus if s>0 else minus
    return tuple(math.fsum(q*r for q,r in zip(values,line,strict=True)) for line in weights)
from zlib import crc32
_words38=re.compile(r'[а-я]{3,}|[a-z]{3,}')
def codes38(text):
    seq=[]
    for word in _words38.findall(text.lower().replace('ё','е')):
        s='^'+word+'$'
        seq.extend(crc32(s[i:i+3].encode())&4095 for i in range(len(word)))
    return tuple(seq)
def _query38(pair,tables):
    names=[r[0] for r in pair[1]]
    keys=dict.fromkeys(names)
    slots=[codes38(name) for name in keys]
    score=[tuple(sum(row[k] for k in items)/(len(items)*den) if items else 0. for items in slots)
           for row,den in zip(tables,(31,64),strict=True)]
    if len(names)==len(slots):return score
    return [tuple(map(dict(zip(keys,values)).__getitem__,names)) for values in score]
def _summary38(values,pair,bounds,g):
    avg=_mean33
    b,tok=pair
    n=len(values);a=avg(values);m=max(1,n//3)
    var=math.sqrt(max(0.,avg([t*t for t in values])-a*a))
    missing=[not q[5] for q in b['lm']]
    doc=avg([v for v,f in zip(values,missing) if not f])
    fresh=avg([v for v,f in zip(values,missing) if f])
    claim=avg([v for v,f,t in zip(values,missing,tok) if f and (t[3] or t[4] or t[5])])
    product=[v*f for v,f in zip(values,missing)]
    portion=[avg(product[max(0,i-2):i+3]) for i in range(n)]
    local=[avg(values[i:j]) for i,j,*_ in bounds]
    out=(a,min(values),max(values),var,doc,fresh,fresh-doc,claim,avg(product),min(portion),max(portion),
         avg(values[:m]),avg(values[-m:]),min(local),max(local),a*(g-.7))
    return tuple(int(round(4096.*t)) for t in out)
def features38(pair,bounds,tables,g):
    u,v=_query38(pair,tables)
    return _summary38(u,pair,bounds,g)+_summary38(v,pair,bounds,g)
def correction38(x,h):
    mu,scale,coeff=h
    assert len(coeff)==2
    v=tuple(max(-3.,min(3.,(a-b)*s/1048576.)) for a,b,s in zip(x,mu,scale,strict=True))
    e,t=(math.fsum(q*r for q,r in zip(v,w,strict=True))/4096. for w in coeff)
    return e,t,min(.16,max(-.16,.5*(e+t)/9.))
def active38(gnew,g,w,possible,coding,head):
    if not possible:return gnew>=.70
    side=g>=.70
    s=-1 if side else 1
    values=vector33(coding,gnew,w)
    offset=_offset33(values,s,head)
    p=1./(1.+math.exp(-_clip33(math.log(13./27.)+9.*(gnew-.70),6.)))
    prior=(s*(2.*p-.65),s*(p-1.),0.,0.,0.)
    a,b,c,d,e=(s*(v+.25*y) for v,y in zip(prior,offset,strict=True))
    value=a+.1*b+.1*c+.2*d+.1*e
    return value>=-.08 if side else value>0.
def switch38(a,pair,bounds,g,on,possible,model,context,clean_document):
    x=features38(pair,bounds,model['tables'],g)
    gnew=g+.5*correction38(x,model['letters'])[2]
    if not possible:return gnew>=.70
    if context[3] is None:context[3]=evidence33(context[0],a,clean_document)
    coords=pair[0]['coords']
    w=sum(any(l<=x<=h or l<=y<=h for l,h in on) for x,y in coords)/len(coords)
    return active38(gnew,g,w,possible,context[3],model['xz'][1])

def signals196(pair,model,ratio,channels,material=None):
    lm=pair[0]['lm']
    theta=model['theta']
    cond=model['conditional']
    xs,fs=(ratio(lm,cond),channels(lm,theta)) if material is None else material
    cut=[(*t[:3],0,0,*t[5:8],0,0,t[10]) for t in lm]
    def clamp(x):return min(12.,max(-12.,x))
    return tuple(tuple(map(clamp,(x,y,x-y,1.-f[4],f[3]-r[3],.5*int(bool(a[6]))+.5*int(bool(a[7])))))
        for a,x,y,f,r in zip(lm,xs,ratio(cut,cond),fs,channels(cut,theta),strict=True))
def margin196(g):return min(.90,max(-.90,3.2*(g-.7)))
def features196(pair,span,g,raw):
    b,words=pair
    n=len(raw)
    imp=[i for i,w in enumerate(words) if w[3] or w[4] or w[5]]
    inside=[i for i,(l,r) in enumerate(b['coords']) if any(p<=l<=q or p<=r<=q for p,q in span)]
    avg=_mean33
    x=[1.,margin196(g),len(inside)/n,avg([not a[5] for a in b['lm']])]
    k=max(1,n//3)
    for xs in zip(*raw,strict=True):
        near=[avg(xs[max(0,i-2):i+3]) for i in range(n)]
        chunks=[avg(xs[l:h]) for l,h,*_ in b['bounds']]
        center=avg(xs)
        x.extend((center,avg([xs[i] for i in imp]),max(near),avg(xs[:k]),avg(xs[-k:]),
            avg([xs[i] for i in inside])-center,max(chunks)-min(chunks)))
    return tuple(int(round(4096.*t)) for t in x)
def score196(x,head):
    means,scale,weights=head
    return round(math.fsum(min(3.,max(-3.,(t/4096.-u)*r))*w for t,u,r,w in zip(x,means,scale,weights,strict=True)),10)
def below196(g,u):
    return round(abs(margin196(g))+.75*u,10)<-.14
def drop196(pair,original,g,model,ratio,channels,material=None):
    raw=signals196(pair,model,ratio,channels,material)
    return below196(g,score196(features196(pair,original,g,raw),model['gate196']))

from functools import lru_cache
from .product import _rt64_compile,_L64
@lru_cache(maxsize=1)
def _adjust_factory64():
    """Optional exact-context edit evidence. All offsets refer to the unmodified answer."""
    import re

    _NO=(),False
    _END=_rt64_compile(_L64[144],0)
    _NUM=_rt64_compile(_L64[145],0)
    _RISK=_rt64_compile(_L64[146],2)
    _NEG=_rt64_compile(_L64[147],0)

    def _clean(s):return ' '.join(s.split())

    def _parts(s):
        i=0
        for m in _END.finditer(s):
            part=s[i:m.start()]
            if part.strip():yield i,part
            i=m.end()

    def _value(s):
        if len(s)>64:raise ValueError
        a,_,b=''.join(s.lstrip('+-−').split()).replace(',','.').partition('.')
        if len(a)<=3 and a.strip('0') and len(b)==3:raise ValueError
        if len(a)==2 and a[0]=='0' and len(b)==2 and '.' in s:raise ValueError
        a,b=a.lstrip('0'),b.rstrip('0')
        return bool((a or b) and s[0] in '-−'),a,b

    def _parse(p,s):
        hits=list(_NUM.finditer(s))
        if re.search(r'\d',_NUM.sub('',s)):raise ValueError
        vals=tuple(_value(m[0]) for m in hits)
        if len(hits)!=1:return _clean(s),vals,None
        l,h=hits[0].span()
        return (_clean(s[:l]),_clean(s[h:])),vals,(p+l,p+h-1)

    def details64(document,answer):
        if not (isinstance(document,str) and isinstance(answer,str) and
                0<len(answer)<=4096 and 0<len(document)<=65536):return _NO
        if answer==document or re.search('[!?]',answer+document):return _NO
        numeric=re.search(r'\d',answer)
        if not numeric and 'не' not in answer:return _NO
        ds=list(_parts(document))
        qs=list(_parts(answer))
        if len(ds)!=len(qs):return _NO
        if len(ds)==1:
            m=_NEG.fullmatch(_clean(qs[0][1]))
            base=_clean(ds[0][1])
            if m and ' '.join(m.groups())==base and not _RISK.search(base):return (),True
        if not numeric:return _NO
        seen=set()
        old=set()
        new=set()
        out=[]
        try:
            for d,q in zip(ds,qs):
                k,x,_=_parse(*d)
                j,y,pos=_parse(*q)
                if k!=j:return _NO
                if pos:
                    anchor=k[0] if len(k[0].split())>=2 else k
                    if anchor in seen:return _NO
                    seen.add(anchor)
                old.update(x)
                if x==y:continue
                if not pos:return _NO
                ctx=' '.join(k)
                if _RISK.search(ctx) or len(re.findall(r'[^\W\d_]{2,}',ctx))<2:return _NO
                new.update(y)
                out.append(pos)
        except ValueError:return _NO
        return (tuple(out),False) if new.isdisjoint(old) else _NO

    _PORTION=_rt64_compile(_L64[148],2)
    _WORD_NUMBER=_rt64_compile(_L64[149],2)
    _UNITS=(_rt64_compile(_L64[150],2),_rt64_compile(_L64[151],2),_rt64_compile(_L64[152],2),_rt64_compile(_L64[153],2),_rt64_compile(_L64[154],2))
    def _edits_signal(document,answer):
        nums,neg=details64(document,answer)
        if not (neg or nums):return _NO
        if _PORTION.search(answer) or _PORTION.search(document):return _NO
        if nums:
            if _WORD_NUMBER.search(document) or _WORD_NUMBER.search(answer):return _NO
            if any(len({s.lower() for s in p.findall(document)})>1 for p in _UNITS):return _NO
        return nums,neg

    def _many(d,s,nums,spans):
        if len(nums)<2 or any(l<=b and a<=h and (a>l or b<h) for a,b in spans for l,h in nums):return False
        values=set()
        for t in d,s:
            parts=list(_parts(t))
            if len(parts)!=len(nums):return False
            for part in parts:
                k,x,_=_parse(*part)
                if not re.search(r'[^\W\d_]{2,}',k[0]) or not any(p.fullmatch(k[1]) for p in _UNITS):return False
                values.update(x)
        return len(values)==2*len(nums)

    def adjust64(document,answer,intervals,events):
        if not intervals:return intervals,events
        nums,neg=_edits_signal(document,answer)
        if neg and len(intervals)==1:
            l,r=intervals[0]
            match=re.search(r'\bне\b',answer)
            if match and l<match.end() and match.start()<=r:
                return intervals,((l,r,'contradiction'),)+events
        if nums and all(any(a<=l<=h<=b for l,h in nums) for a,b in intervals) and (
                all(any(a<=l<=h<=b for a,b in intervals) for l,h in nums) or _many(document,answer,nums,intervals)):
            return nums,tuple((l,h,'number') for l,h in nums)+events
        return intervals,events

    return adjust64

