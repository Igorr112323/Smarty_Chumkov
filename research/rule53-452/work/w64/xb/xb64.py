"""Evidence alignment for XB, CPython 3.10+.
All anchor indexes belong to a single request. No corpus text, IDs or language
vectors from other requests. All positions are inclusive Unicode indices.
"""
import re,math
_SPACE=re.compile(r'\S+')
_WORD=re.compile(r"\d+(?:[.,:/-]\d+)*|[^\W\d_]+(?:[-'][^\W\d_]+)*",re.U)
_HEAD=re.compile(r'(?m)^[ \t]*##[ \t]+\d+[ \t]*\r?(?:\n|$)')
_SENT=re.compile(r'[.!?…]+[»"\')\]]*$')
_LIMITS=re.compile(r'[\n\r]')
_SHORT=frozenset('г. гг. т. е. д. с. стр. кв. млн. тыс. в. вв. руб. др. им. см. н. доц. проф. п. ун-т. ул. обр. рис.'.split())
_LIGHT=frozenset(('а без был была были было быть будет бы в во как уже более до его ее если еще же за и из или их к ко ли для на не но о об он она они от по при '
 'с со так также такой том то тоже у что чтобы это этот которые между который которая котором которого всех тем тому этой тот тем их них ему его эти или через такая могут может наиболее является являются например').split())
_NEG=frozenset('не нет без нельзя нельзя незачем никогда никаких ничего нигде вовсе отсутствует против запрещено лишь только исключительно'.split())
_REF=('нет информац','нет в документ','нет данн','сведений о','нет сведени','не указан','не упомин','не содерж','не известн','отсутству','нельзя сказ','неизвест','не говорит','трудно опред','невозможно','недостаточ','не приводит','не сообщ','не дан','не раскры','не уточн','не опис','не представлен')
_TOP=('документ','текст','фрагмент','предоставлен','приведен','источник','сведени','контекст','информац','вопрос','упомин')
_LINK=('поэтому','однако','например','таким образом','позволя','также','в том числе','кроме того','тем не менее','благодаря','следовательно','частности','результат','оказыва','способств','одним из','поскольку','обеспеч','различн','включа','связан','возможн','обусловлен','други','основн')
_MODAL=('можно','может','могут','возможно','необходимо','долж','вероят','скорее','как правило','всегда','все','только','нельзя','именно','исключительн','очень','значительн','наиболее','часто','обычно','важн')
def _bounds(s,cap=85):
    start=None
    units=[]
    n=0
    end=0
    for m in _SPACE.finditer(s):
        if start is not None and _LIMITS.search(s,end,m.start()):
            units.append((start,end-1));start=None
        if start is None:
            start=m.start();n=0
        end=m.end();n+=1
        token=m.group()
        if n>=cap or (_SENT.search(token) and token.lower() not in _SHORT and not (len(token)==2 and token[0].isupper())):
            units.append((start,end-1));start=None
    if start is not None:units.append((start,end-1))
    if len(units)>32:
        step=(len(units)+31)//32
        units=[(units[i][0],units[min(len(units),i+step)-1][1]) for i in range(0,len(units),step)]
    return units

def _tokenize(s):
    out=[]
    for m in _WORD.finditer(s):
        raw=m.group()
        z=raw.lower().replace('ё','е')
        num=z[0].isdigit()
        nm=int(not num and raw[0].isupper() and len(z)>2 and (m.start()>1 or raw.isupper()))
        if num:z=z.replace(',','.').lstrip('0') or '0'
        if not num and z in _LIGHT and z not in _NEG:continue
        key=z if num else z[:min(6,max(4,len(z)-2))]
        out.append((z,key,int(num),nm,int(z in _NEG),m.start()))
    return out

def _ngrams(z):
    if len(z)<4:return (z,)
    return tuple(z[i:i+3] for i in range(len(z)-2))

def _source(d):
    # Inverted postings and frequencies are local to this document.
    cleaned=_HEAD.sub('\n',d)
    sentences=_bounds(cleaned,65)
    by=[];hits={};words=set();soft=set();allgrams=set();offset=0;pos={}
    for i,(a,b) in enumerate(sentences):
        q=_tokenize(cleaned[a:b+1])
        ks={u[1] for u in q}
        by.append((ks,set(u[0] for u in q if u[2]),sum(t[4] for t in q),len(q)))
        for z,key,_,_,_,_ in q:
            words.add(z);soft.add(z[:4]);allgrams.update(_ngrams(z))
            pos.setdefault(key,[]).append(offset);offset+=1
        for k in ks:hits.setdefault(k,[]).append(i)
    return (cleaned,cleaned.lower().replace('ё','е'),words,soft,allgrams,by,hits,pos,offset)
def _mean(values):
    return sum(values)/max(1,len(values))
def _norm(x,v):
    return x/(v+x)
def _alignment(text,src):
    clean,flat,words,soft,gramset,by,hits,pos,nd=src
    s=text.lower().replace('ё','е')
    parts=_tokenize(text)
    n=len(parts)
    labs=[q[1] for q in parts]
    wt=[(1+min(10,len(z))/10+int(u or num)+neg)/(1+0.15*len(hits.get(k,()))) for z,k,num,u,neg,_ in parts]
    scores=[0.]*len(by)
    for k,weight in zip(labs,wt):
        for ix in hits.get(k,()):scores[ix]+=weight
    best=sorted(range(len(by)),key=lambda j:-scores[j])[:3]
    row=by[best[0]] if best else (set(),set(),0,0)
    top,nums,neg,n_top=row
    top2=top | (by[best[1]][0] if len(best)>1 else set())
    bm=sum(wt) or 1.
    exact=[];root=[];rough=[];ngram=[];local=[];local2=[]
    inserts=length=run=streak=0
    ordered=gapped=close=same=bridged=odd=0
    active={};matched=0;mem=0
    weight_lost=0.;label_pos=[];first=last=0
    for i,(z,k,b,nm,ng,st) in enumerate(parts):
        curr=pos.get(k,())
        exact.append(int(z in words));root.append(int(bool(curr)))
        rough.append(int(z[:4] in soft))
        gs=_ngrams(z)
        ngram.append(sum(c in gramset for c in gs)/len(gs))
        local.append(int(k in top));local2.append(int(k in top2))
        if not curr:weight_lost+=wt[i]
        if curr:
            matched+=1;length=0
            # Longest common substring and local monotonic alignment of anchors.
            nexts={};links=[];link2=[]
            for p in curr:
                q=1+active.get(p-1,0)
                streak=max(streak,q)
                nexts[p]=q
                if p-1 in active:same+=1
                if any(p-u in active for u in range(1,5)):links.append(1)
                if any(p+u in active for u in range(1,6)):link2.append(1)
            if links:close+=1
            if link2 and not links:odd+=1
            b0=next((p for p in curr if p>=mem),None)
            if b0 is not None:
                ordered+=1
                if b0-mem<=6:gapped+=1
                mem=b0+1
            active=nexts
            if i>1 and not root[-2] and root[-3]:bridged+=1
            label_pos.append(curr[0]/max(1,nd))
            if not first:first=i+1
            last=i+1
        else:
            active={}
            if not length:inserts+=1
            length+=1;run=max(run,length)
    denom=max(1,n)
    negs=sum(u[4] for u in parts)
    rare=[j for j,k in enumerate(labs) if len(hits.get(k,()))<2]
    number=[j for j,t in enumerate(parts) if t[2]]
    names=[j for j,t in enumerate(parts) if t[3]]
    negated=[j for j,t in enumerate(parts) if t[4]]
    long=[j for j,t in enumerate(parts) if len(t[0])>=7]
    unique=set(labs);head=min(n,4)
    tails=max(0,n-4)
    # Local vs distributed matches and uncertainty around a missing value.
    xs=[_mean(exact),_mean(root),_mean(rough),_mean(ngram),min(ngram,default=0.),
        _mean(local),_mean(local2),sum(v*w for v,w in zip(local,wt))/bm,weight_lost/bm,
        (matched-sum(local))/denom,(sum(local2)-sum(local))/denom,
        (scores[best[0]]-scores[best[1]])/bm if len(best)>1 else 0.,
        sum(i>0 for i in scores)/max(1,len(by)),_mean(root[:head]),_mean(root[tails:]),
        _mean(local[:head]),_mean(local[tails:]),_mean(ngram[:head]),_mean(ngram[tails:]),
        first/denom,last/denom,streak/denom,_norm(streak,4),run/denom,_norm(run,3),
        inserts/denom,_norm(inserts,4),_norm(n-matched,3),_norm(n-matched,14),bridged/denom,
        ordered/denom,gapped/denom,close/denom,odd/denom,min(1.,same/denom),
        _mean(label_pos),max(label_pos,default=0)-min(label_pos,default=0),
        len(unique)/denom, len(unique&top)/max(1,len(unique|top)),_norm(n,7),
        _norm(n,25),_norm(n,65),nd/max(1,nd+n),_norm(nd,90),_norm(nd,360),
        _norm(len(by),5),_norm(len(by),18),_norm(len(text),250),_norm(n_top,15),
        n/(n+n_top+1),len(text)/(len(text)+len(clean)+1),int(s.strip() in flat),int(text.strip() in clean)]
    for group in (rare,number,names,negated,long):
        bad=sum(1-root[i] for i in group);off=sum(1-local[i] for i in group)
        xs.extend((int(bool(group)),_norm(len(group),3),len(group)/denom,int(bad>0),_norm(bad,2),bad/max(1,len(group)),off/max(1,len(group)),_mean([ngram[i] for i in group])))
    missing=[i for i in number if not exact[i]]
    mismatch=int(bool(missing) and bool(nums))
    numeric_neighbor=sum((i>0 and local[i-1]) or (i+1<n and local[i+1]) for i in missing)
    xs.extend((mismatch,mismatch*_mean(local),numeric_neighbor/max(1,len(number)),int(bool(missing)),
        int(bool(number) and not nums),int(bool(negs)!=bool(neg)),int(bool(negs) and not neg),
        sum(x not in words and len(x)>=5 and x[:4] in soft for x in {t[0] for t in parts})/denom,
        int(any(t[3] and not root[j] and 0<j<n-1 for j,t in enumerate(parts))),
        _mean([int(i>0 and local[i-1]) for i in names if not root[i]])))
    flags=[]
    for group in (_REF,_TOP,_LINK,_MODAL):
        count=sum(k in s for k in group)
        flags.append(int(bool(count)))
        xs.extend((int(bool(count)),_norm(count,2),_norm(count,6),count/denom))
    refusal,meta,link,modal=flags
    xs.extend((int(refusal and meta),refusal*_mean(root),refusal*_norm(n,12),refusal*int(bool(number)),
               meta*_mean(local),link*weight_lost/bm,modal*_mean(root),_mean(root)*_norm(nd,90),
               (1-_mean(local))*_norm(nd,180),_mean(root)*_norm(n,30)))
    for q in ('\n','*','«','"','—','(',':',',','.','%',';','/'):
        xs.append(_norm(text.count(q),2))
    return xs

def _five(vectors):
    out=[]
    for i,values in enumerate(zip(*vectors)):
        col=[v/15 for v in values] if i==3 else list(values)
        s=sorted(col); n=len(col)
        a=sum(col)/n
        out.extend((a,math.sqrt(sum((x-a)**2 for x in col)/n),s[0],s[n//5],s[n//2],s[4*n//5],s[-1],
                    _mean(col[:4]),_mean(col[-4:]),_mean([int(x<.3) for x in col])))
    return out
def prep64(doc,answer):
    src=_source(doc)
    segments=_bounds(answer)
    whole=(segments[0][0],segments[-1][1])
    glob=_alignment(answer,src)
    loc=[glob] if len(segments)==1 else [_alignment(answer[l:h+1],src) for l,h in segments]
    return (segments,whole,glob,loc,answer.strip() in src[0])
def _toint(v):
    return [int(round(x*10000)) for x in v]
def make64(prep,tokens):
    segs,w,glob,loc,exact=prep
    n=len(segs)
    slices=[]
    b=0
    for l,h in segs:
        j=b
        while b<len(tokens) and tokens[b][0]<=h:
            assert l<=tokens[b][0]<=tokens[b][1]<=h
            b+=1
        assert j<b
        slices.append((j,b))
    assert b==len(tokens)
    ch=[t[2] for t in tokens]
    fc=_five(ch)
    base=glob+fc
    gathered=[u+_five(ch[i:j]) for u,(i,j) in zip(loc,slices)]
    idx=(0,1,3,5,6,8,9,13,14,21,24,26,28,30,32,40,41,49,51,61,66,72,78,93,94,95,103,107,111,115,119,
         len(glob),len(glob)+10,len(glob)+20,len(glob)+30,len(glob)+40)
    extra=[_norm(n,2),int(n==1),int(n==2),_norm(len(ch),20),max(j-i for i,j in slices)/len(ch)]
    for t in idx:
        values=[v[t] for v in gathered]
        extra.extend((min(values),max(values),max(values)-min(values),_mean(values),values[-1]-values[0]))
    g=_toint(base+extra)
    ls=[]
    for t,(u,(i,j)) in enumerate(zip(gathered,slices)):
        f=[t/max(1,n-1),int(t==0),int(t==n-1),i/len(ch),j/len(ch),(j-i)/len(ch),_norm(n,2)]
        f.extend(u[k]-base[k] for k in idx)
        f.extend(base[k] for k in idx)
        for v in (gathered[max(0,t-1)],gathered[min(t+1,n-1)]):
            f.extend(u[k]-v[k] for k in idx[:15])
        ls.append(_toint(u+f))
    return g,ls
def _tree(steps,x):
    ix=0
    while True:
        row=steps[ix]
        f=row[0]
        if f<0:return row[1:]
        ix=ix+1 if x[f]<=row[1] else row[2]
def predict64(model,x):
    result=[]
    for alg,head in model.items():
        if alg=='R':
            center,dev,coefs=head
            b=[max(-3.5,min(3.5,(v-c)*s)) for v,c,s in zip(x,center,dev)]
            y=[q[-1]+sum(u*v for u,v in zip(b,q)) for q in coefs]
        else:
            base,rate,trees=head
            y=list(base)
            for t in trees:
                a,b,c=_tree(t,x)
                y[0]+=rate*a;y[1]+=rate*b;y[2]+=rate*c
        result.append(tuple(max(0.,min(1.,v)) for v in y))
    if len(result)==1:return result[0]
    return tuple(sum(q)/len(q) for q in zip(*result))
def evidence64(prep,tokens,model):
    g,ls=make64(prep,tokens)
    return (prep[0],prep[1],prep[-1],len(tokens),predict64(model['g'],g),[predict64(model['l'],x) for x in ls])
def _local(triples):
    return [.45*u+.35*f+.20*c for u,f,c in triples]
def risks64(info):
    _,_,_,_,(p,v,h),l=info
    return (p,.65*p+.35*v,.60*p+.20*h+.20*max(_local(l)),.72*p+.28*h)
def options64(info):
    seg,whole,exact,n,(_,_,h),triples=info
    if exact:return [()]*25
    direct=(whole,)
    if len(seg)==1:return [direct]*25
    vals=_local(triples)
    top=max(vals)
    im=vals.index(top)
    threshold=max(.6*u+.4*c for u,f,c in triples)
    def window(l,r):return (seg[l][0],seg[r][1])
    def regions(cut,count):
        spans=[];i=0
        while i<len(seg):
            if vals[i]<cut*top:
                i+=1;continue
            j=i+1
            while j<len(seg) and vals[j]>=cut*top:j+=1
            spans.append((-sum(vals[i:j]),window(i,j-1)))
            i=j
        return tuple(sorted(span for cost,span in sorted(spans)[:count]))
    near=[i for i,v in enumerate(vals) if v>=.75*top]
    candidates=[(seg[im],),(window(near[0],near[-1]),),regions(.70,1),regions(.80,2)]
    out=[direct]
    for pred in candidates:
        for alpha in (.75,1.,1.25,1.60,2.,None):
            out.append(direct if alpha is not None and h>=alpha*threshold else pred)
    return out
def decide64(info,recipe):
    algo,score,penalty,gate,bounds=recipe
    risk=risks64(info)[score]-(penalty if info[3]>40 else 0.)
    return options64(info)[bounds] if risk>=gate else ()
def infer_rows64(doc,answer,model,tokens):
    return decide64(evidence64(prep64(doc,answer),tokens,model),model['recipe'])
def infer64(doc,answer,model):
    from .product import token_rows64
    return infer_rows64(doc,answer,model,token_rows64(answer,doc,theta=model['theta']))
