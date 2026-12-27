"""Evidence in local source windows, without persistent vocabulary."""
import math,re
import ground63 as base

_WORD=re.compile(r'\d+(?:[.,]\d+)*|[^\W\d_]+(?:[-\u2011][^\W\d_]+)*',re.UNICODE)
_BREAK=re.compile(r'[.!?\n]')
_CUES=(
('не говоря','не указан','не содерж','не упом','не приводит','не представ','отсутств','нет информации','нет сведений','нет данных'),
('предоставлен','приведен','приведён','представлен','упомянут','контекст','документ','источник'),
('важн','позвол','особое','эффект','систем','развит','решени','обеспеч','вызыва','услови'),
('различн','разнообраз','некотор','определён','определен','в целом','многие','могут','часто','общем','широк'),
('нужно','должн','можно','учит','провести','необходимо','использ','примен','следует','нужн'),
('однако','несмотря','если','вместе','впрочем','тогда','хотя','при этом','помимо','следовательно','при условии','причем'),
('по данным','исслед','говорит','показ','согласн','данн','известн','вопрос','точн','ответ'),
('таких как','в том числе','например','а также','следующ','включая','такие как','таким образом','могут быть'),
('всегда','только','именно','никогда','является','представляет','все','кажд','любой','нельзя','отличаются'),
('год','место','стал','веке','время','назван','было','перв','послед','день','дата','после','период'))
_AUX=frozenset(('был была были этот это или такая либо потому можно после этом этой том когда которого что уже чтобы еще будет '
                 'около как его они имеют через котором которая которые может могут также очень однако имеет при как если году том где '
                 'него почему есть нее нет или для над она он или являлось включая который которой так являются этом это среди одно '
                 'одним является всех тех только вместе для часто быть этом той это там ответ которой каком его между когда какой как '
                 'например связано либо она как так называемый того чего две пока году лет тот что которое они разные уже млн этих').split())

def _trigrams(w):
    return [w[k:k+3] for k in range(len(w)-2)]

def _key(raw,memo):
    v=memo.get(raw)
    if v is not None:return v
    x=raw.lower().replace('ё','е').replace(',','.')
    digit=x[0].isdigit()
    stem=base.stem(x) if len(x)>3 and not digit else x
    active=digit or len(x)>2 and x not in _AUX
    x0=(x,stem,active,digit,len(x)>1 and raw[0].isupper())
    if len(memo)<18000 and len(raw)<128:memo[raw]=x0
    return x0
def _index(doc,memo):
    exact=set()
    corpus={}
    tri=set()
    suffix=set()
    head=set()
    longgrams=set()
    context={}
    df={}
    links=set()
    order=[]
    last=None
    bounds=0
    sent=0
    loc=0
    n=0
    digits=set()
    caps=set()
    for m in _WORD.finditer(doc):
        gap=doc[bounds:m.start()]
        if _BREAK.search(gap):
            sent+=1
            last=None
        bounds=m.end()
        word,key,active,num,cap=_key(m.group(),memo)
        n+=1
        exact.add(word)
        if not active:continue
        if num:digits.add(word)
        if cap:caps.add(key)
        if word not in longgrams:
            longgrams.add(word)
            tri.update(_trigrams(word))
            head.add(word[:5])
            suffix.add(word[-4:])
        corpus[key]=corpus.get(key,0)+1
        # Two interleaved 24-content-term windows, plus punctuation units.
        bins=(sent*3,(loc//24)*3+1,((loc+12)//24)*3+2)
        if key not in context:context[key]=set()
        if len(context[key])<60:context[key].update(bins)
        for x in bins:df[x]=df.get(x,0)+1
        if last is not None:links.add((last,key))
        order.append(key)
        loc+=1
        last=key
    return (exact,corpus,tri,head,suffix,context,df,links,n,loc,digits,caps,sent)

def _lexemes(s,index,memo,sim):
    exact,counts,trigrams,h,suf,ctx,df,bigrams,n,total,ds,ns,_=index
    rows=[]
    prev=None
    nw=0
    for m in _WORD.finditer(s):
        w,k,active,num,cap=_key(m.group(),memo)
        nw+=1
        if not active:continue
        seen=counts.get(k,0)
        same=int(w in exact)
        if same:
            overlap=1.
        elif w in sim:
            overlap=sim[w]
        else:
            tg=_trigrams(w)
            overlap=sum(x in trigrams for x in tg)/max(1,len(tg))
            if len(sim)<12000:sim[w]=overlap
        h5=int(w[:5] in h)
        suffix=int(w[-4:] in suf)
        weight=1.+.4*num+.2*(cap and nw>1)+min(.5,len(w)*.04)
        score=max(same,.93*(seen>0),.60*h5+.20*overlap,.48*overlap)
        rows.append((k,same,seen,overlap,h5,suffix,int(num),int(cap and nw>1),
                     weight,score,int((prev,k) in bigrams),m.start()/max(1,len(s))))
        prev=k
    return rows,nw
def _stats(values):
    if not values:return (0.,)*6
    n=len(values)
    mean=sum(values)/n
    return (mean,min(values),max(values),sum(z*z for z in values)/n-mean**2,
            sum(v<.5 for v in values)/n,sum(v>=.95 for v in values)/n)
def _vector(s,rows,wc,index):
    exact,counts,trigrams,h,suf,ctx,df,bigrams,n,total,ds,ns,sent=index
    top={}
    rare={}
    first={}
    distinct=set()
    xs=[];os=[];coh=[]
    gap=best=0
    weakest=supported=0.
    last=None
    keys=digits=names=unseen=unknown=direct=absnum=absname=firstcap=0
    q=wt=frac=0.
    prev=()
    l=middle=r=0.
    for i,(k,same,c,overlap,h5,suffix,num,cap,w,z,link,pos) in enumerate(rows):
        if k not in distinct:
            if c:
                for j in ctx[k]:
                    top[j]=top.get(j,0)+1
                    rare[j]=rare.get(j,0.)+w/(1.+math.log(c))
                    if pos<.5:first[j]=first.get(j,0)+1
            distinct.add(k)
        direct+=same
        keys+=bool(c)
        digits+=num
        names+=cap
        if cap and c==0:absname+=1
        if num and not same:absnum+=1
        if c==0 and not h5:unknown+=1
        if c==0 and not same and overlap<.5:unseen+=1
        gap=gap+1 if z<.7 else 0
        best=max(best,gap)
        q+=z*w
        wt+=w
        if pos<.333:l+=z
        elif pos>.666:r+=z
        else:middle+=z
        if i:
            a=ctx.get(k)
            coh.append(.55*link+.45*int(bool(a and prev and not a.isdisjoint(prev))))
        prev=ctx.get(k)
        xs.append(z)
        os.append(overlap)
    den=max(1,len(rows))
    div=max(1,len(distinct))
    bestone=max(top.values(),default=0)
    sec=max([v for v in top.values() if v<bestone],default=0)
    loc=max((v/math.sqrt(df[j]*div) for j,v in top.items()),default=0.)
    dmax=max(rare.values(),default=0.)
    senthit=max((v for j,v in top.items() if j%3==0),default=0)
    t=s.lower()
    cue=[]
    for pool in _CUES:
        hit=[t.find(z) for z in pool]
        where=[p for p in hit if p>=0]
        cue.extend((len(where),min(where)/max(1,len(t)) if where else -1.))
    windows=[]
    for width in (4,8,16):
        if den<=width:
            mn=mx=sum(xs)/den
        else:
            value=sum(xs[:width])
            mn=mx=value
            for i in range(width,len(xs)):
                value+=xs[i]-xs[i-width]
                if value<mn:mn=value
                if value>mx:mx=value
            mn/=width
            mx/=width
        windows.extend((mn,mx,mx-mn))
    return (len(rows),wc,wc/max(1,n),len(distinct),len(distinct)/den,len(distinct)/max(1,len(counts)),
            direct/den,keys/den,digits,names,absnum,absname,absname/max(names,1),absnum/max(digits,1),unknown,unseen,
            unknown/den,unseen/den,best,best/den,q/max(wt,1),l/den,middle/den,r/den,(r-l)/den,
            bestone,sec,bestone/div,bestone/max(1,keys),senthit/div,dmax/div,loc,
            (keys-bestone)/den,len(top)/den,len(bigrams)/max(1,total),len(ds)/max(1,n),len(ns)/max(1,n),
            sent/max(1,n),len(exact)/max(1,n),len(counts)/max(1,total),total/max(n,1),
            max(first.values(),default=0)/div,math.log1p(n),math.log1p(total)) + _stats(xs)+_stats(os)+_stats(coh)+tuple(windows+cue)
def augment(a,d,blocks):
    memo={}
    idx=_index(base._HDR.sub('\n',d),memo)
    sim={}
    result=[]
    for block in blocks:
        units=[]
        spans=block['bounds']
        for l,r,b,e,c in spans:
            s=a[b:e+1]
            terms,n=_lexemes(s,idx,memo,sim)
            units.append(_vector(s,terms,n,idx))
        if len(units)>1:
            s=a[spans[0][2]:spans[-1][3]+1]
            terms,n=_lexemes(s,idx,memo,sim)
            broad=_vector(s,terms,n,idx)
        else:broad=units[0]
        cols=(6,7,10,11,16,17,19,20,27,31,44,50,56,62,65,68)
        mix=()
        for j in cols:
            values=[v[j] for v in units]
            mix+=(min(values),max(values),sum(values)/len(values),max(values)-min(values),
                  values[0],values[-1])
        g=base._fixed(broad+mix)
        locals_=[]
        for i,u in enumerate(units):
            context=()
            prev=units[max(0,i-1)]
            nxt=units[min(len(units)-1,i+1)]
            for j in cols:context+=(u[j]-broad[j],u[j]-prev[j],u[j]-nxt[j])
            locals_.append(base._fixed(u+context)+g)
        result.append((g,locals_))
    return result
def matrix(b,aux,theta):
    x,u,tok=base.matrix(b,theta)
    return x+aux[0],[f+e for f,e in zip(u,aux[1])],tok
def predict_h(models,x):
    out=[]
    for b,trees in models:
        y=b
        for nodes in trees:
            i=0
            while True:
                key,cut,j=nodes[i]
                if key<0:y+=cut;break
                if x[key]<=cut:i+=1
                else:i=j
        out.append(min(1.,max(0.,y)))
    return out
def predict_f(trees,x):
    a=b=c=0
    for nodes in trees:
        i=0
        while True:
            key,cut,j,y=nodes[i]
            if key<0:
                a+=cut;b+=j;c+=y;break
            if x[key]<=cut:i+=1
            else:i=j
    scale=1000000*len(trees)
    return (a/scale,b/scale,c/scale)
def average(a,b):
    p,d,f,t,h=a
    q,g,l,u,v=b
    return ((p+q)*.5,(d+g)*.5,(f+l)*.5,tuple((x+y)*.5 for x,y in zip(t,u)),tuple((x+y)*.5 for x,y in zip(h,v)))
def prediction(block,extra,model,early=None):
    x,u,tok=matrix(block,extra,model['theta'])
    res={}
    for key,fn in [('F',predict_f),('H',predict_h)]:
        if key in model:
            g,l=model[key]
            p,d,f=fn(g,x)
            local=[fn(l,row) for row in u]
            res[key]=(p,d,f,tuple(v[0] for v in local),tuple(v[1] for v in local))
    if 'H' in res and 'F' in res:
        res['M']=average(res['H'],res['F'])
        if early is None and 'E' in model:early=base.predict(block,model)[0]['E']
        if early is not None:
            p,d,t=early
            a,b,f,u,h=res['M']
            res['J']=((p+a)*.5,(d+b)*.5,f,tuple((x+y)*.5 for x,y in zip(t,u)),h)
    return res,tok
def risks(values):
    p,d,f,t,h=values
    c=f/max(p,1.e-6)
    b=tuple((2*x+y)/3 for x,y in zip(t,h))
    return ((p,(p+d)*.5),
        (t,b,(d,)*len(t) if c>=.68 else b,tuple(max(x,d) for x in t) if c>=.55 and d>=.30 else
         tuple(.5*(x+y) for x,y in zip(t,h)),tuple(.5*(x+d) for x in t)))
def decide(bounds,vals,recipe):
    name,gate,mode,cut,threshold,policy=recipe
    gs,ls=risks(vals[name])
    if gs[gate]<cut:return ()
    return base.offsets(bounds,base.regions(bounds,ls[mode],threshold)[policy])

