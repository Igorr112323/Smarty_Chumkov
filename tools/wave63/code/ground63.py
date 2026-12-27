"""Streaming document-grounded language model and features. Pure Python, no corpus keys."""
import math
import re
import zlib
from spanver.module import stem

_TOK = re.compile(r'\S+')
_HDR = re.compile(r'(?m)^[ \t]*##[ \t]+\d+[ \t]*\r?(?:\n|$)')
_CLEAN = re.compile(r"[^\w.,/'+—–-]",re.UNICODE)
_DEC = re.compile(r'\d')
_END = re.compile(r"""[.!?…]["»')\]]*$""")
_SPLIT = re.compile(r'[\n\r]')
_ABBR = frozenset('г. гг. т. е. д. с. стр. кв. млн. тыс. в. вв. руб. др. им. см. н. доц. проф. п. ун-т. ул.'.split())
_STOP = frozenset(('это этою как так что этот того этом этом того тот для при его их ее от или когда если есть был были было была будет '
 'чтобы только уже более также мог этом как могут после быть она они из где может между над ещё но как который которая которое которые '
 'эти этом среди также по через такого может который при этом например либо какой ничего даже своих тех них тем том этот всех другой '
 'части его ее был стать чего там того может этом значит может даже стало всё него том они при этом тоже можно даже через особенно таких '
 'является находится имеет этом только еще при этом также таких какой некоторых другими случае виде более того').split())
_REF = ('нет информации','нет точн','не указан','не содержит','не упомина','нет данных','нет сведений','не предоставл',
 'не приводит','не называ','отсутствует','отсутствуют','не уточн','не опис','нет прям','не сообщ','не представлен',
 'неизвестн','недостаточ','невозможно','затруднительн','нельзя определ','трудно сказ','не могу','не удалось','уточните')
_SOURCE = ('документ','текст','контекст','информац','предоставлен','представленн','материал','сведен','согласно')
_MODAL = ('могут','может','часто','например','возможно','мог бы','в частности','зависит','обычно','иногда','в целом',
 'можно','различн','вероятн','предполож','некотор','включая','среди','как правило','считается','бывает','возможн','однако')
_CAUSE = ('так как','поскольку','поэтому','связано','способств','позволя','чтобы','вследствие','приводит','результат',
 'влияет','связи','в связи','из-за','благодаря','обеспеч','необходимо','для того','использу')
_NEG = frozenset('не нет никогда нигде нельзя запретил запрещено невозможно без отсутствует ни никто'.split())
_SCOPE = frozenset('все каждый всегда только исключительно любой некоторые иногда многие единственный первый последний самый'.split())
_PUN = "–-—_.,:;?!…«»[](){}“”\\\"'*=<>|/~+•●"
def _norm(token,cache):
    cached=cache.get(token)
    if cached is not None:
        return cached
    clean=token.strip(_PUN)
    name=int(bool(clean) and clean[0].isupper() and len(clean)>1)
    lower=clean.lower().replace('ё','е')
    digit=bool(_DEC.search(lower))
    if digit: lower=lower.replace(',','.')
    key=stem(lower) if len(lower)>3 and not digit else lower
    h=zlib.crc32((key or token).encode())&65535
    out=(lower,key,h,int(len(lower)>2 and lower not in _STOP or digit),int(digit),name)
    if len(cache)<16000 and len(token)<=256:cache[token]=out
    return out

def _segments(a):
    """One inclusive unit per sentence or line. Never split a protocol token."""
    st=0
    locations=[]
    units=[]
    last=0
    for m in _TOK.finditer(a):
        token=m.group()
        if locations and len(locations)>st and _SPLIT.search(a,last,m.start()):
            units.append((st,len(locations)))
            st=len(locations)
        locations.append((m.start(),m.end(),token))
        last=m.end()
        if (len(locations)-st>=96 or
                (_END.search(token) and not (token.lower() in _ABBR or
                 (len(token)==2 and token[0].isupper() and token[-1]=='.')))):
            units.append((st,len(locations)))
            st=len(locations)
        if len(locations)>=256:
            if st<len(locations):units.append((st,len(locations)))
            yield locations,units
            st=0
            locations=[]
            units=[]
    if locations:
        if st<len(locations):units.append((st,len(locations)))
        yield locations,units

def _doc(d,cache):
    text=_HDR.sub('\n',d)
    words=set()
    roots={}
    pre=set()
    letters=[]
    one,two,three,anchors,before,after={},{},{},{},{},{}
    prev=older=-1
    signs=0
    chunk=0
    stop=0
    for m in _TOK.finditer(text):
        if _SPLIT.search(text,stop,m.start()):chunk+=1
        stop=m.end()
        raw=m.group()
        word,root,h,content,digit,name=_norm(raw,cache)
        j=len(letters)
        words.add(word)
        if content:
            pre.add(word[:4])
            roots[root]=roots.get(root,0)+1
        anchors[h]=(j,chunk)
        letters.append(h)
        one[h]=one.get(h,0)+1
        if prev>=0:
            pair=prev<<16|h
            two[pair]=two.get(pair,0)+1
            before[pair]=(j,chunk)
            if older>=0:
                triple=older<<32|pair
                three[triple]=three.get(triple,0)+1
                after[triple]=(j,chunk)
        signs+=int(word in _NEG)
        older,prev=prev,h
        if raw[-1] in '.?!':chunk+=1
    return text,words,roots,pre,letters,one,two,three,anchors,before,after,signs,chunk

def _next_counts(doc,rows,history):
    """Return exact mass cardinalities and position-specific context cosine.

    Positions of the same group share a logit. Group expansion is analytical.
    Projections in the aligned five-slot contexts use (offset, word bucket)
    coordinates. Causal gate sizes use no current or future answer symbol.
    """
    text,words,roots,pre,seq,dc,db,dt,anchors,before,after,signs,parts=doc
    n=len(seq)
    tail1=seq[-1] if n else -1
    tail2=(seq[-2]<<16|seq[-1]) if n>1 else -1
    hist,pairs,total,prev,older=history
    keys=[u[2] for u in rows]
    size=len(rows)
    lm=[]
    links=[]
    for i,h in enumerate(keys):
        pb=older<<16|prev
        p=prev<<16|h
        q=pb<<16|h
        dn=dc.get(prev,0)-(prev==tail1) if prev>=0 else 0
        tn=db.get(pb,0)-(pb==tail2) if pb>=0 else 0
        an=hist.get(prev,0)-1 if prev>=0 else 0
        hits=dc.get(h,0)
        du=db.get(p,0)
        dv=dt.get(q,0)
        j=-1
        cosine=0.
        part=-1
        if hits:
            if dv:
                j,part=after[q]
            elif du:
                j,part=before[p]
            elif i+1<size and (h<<16|keys[i+1]) in before:
                k,part=before[h<<16|keys[i+1]]
                j=k-1
            else:
                j,part=anchors[h]
            al=min(2,i)+min(2,size-i-1)+1
            dl=min(2,j)+min(2,n-j-1)+1
            equal=1
            if i and j and seq[j-1]==keys[i-1]:equal+=1
            if i>1 and j>1 and seq[j-2]==keys[i-2]:equal+=1
            if i+1<size and j+1<n and seq[j+1]==keys[i+1]:equal+=1
            if i+2<size and j+2<n and seq[j+2]==keys[i+2]:equal+=1
            cosine=equal/math.sqrt(al*dl)
        links.append((j,part))
        lm.append((n,dn,tn,total,an,hits,du,dv,hist.get(h,0),pairs.get(p,0),cosine))
        hist[h]=hist.get(h,0)+1
        if prev>=0:pairs[p]=pairs.get(p,0)+1
        older,prev=prev,h
        total+=1
    history[2:]=[total,prev,older]
    return lm,links

def channels(lm,theta):
    """One 5-D feature vector per protocol token. Exact normalized attention."""
    # Gate logits are b_i + c_i/(1+n_i); a zero-sized group is masked.
    exp=math.exp
    log=math.log
    offset=theta[:5]
    slope=theta[5:]
    features=[]
    for row in lm:
        norm=1.
        mass=0.
        pd=0.
        pa=1./65536
        entropy=0.
        outputs=1
        for i in range(5):
            n=row[i]
            if n:
                z=offset[i]+slope[i]/(1+n)
                weight=exp(z)
                norm+=weight
                entropy+=weight*(log(n)-z)
                outputs+=n
                evidence=weight*row[5+i]/n
                if i<3:
                    mass+=weight
                    pd+=evidence
                else:
                    pa+=evidence
        l=log(norm)
        probability=(pd+pa)/norm
        features.append(((l+entropy/norm)/log(outputs) if outputs>1 else 0.,
                         mass/norm,row[10],-log(probability),pd/(pd+pa)))
    return features

def _cues(s):
    t=s.lower()
    return (sum(x in t for x in _REF),sum(x in t for x in _SOURCE),sum(x in t for x in _MODAL),
            sum(x in t for x in _CAUSE),int(any(x in t[:98] for x in _REF)),int('однако' in t),
            int('например' in t),int('можно' in t),int('может' in t or 'могут' in t),
            int('документ' in t),int('предоставлен' in t),int('информац' in t),int('контекст' in t),
            int('не ' in t),int('нет ' in t),int('данн' in t),int('работ' in t),
            int('необходим' in t),int('также' in t),int('так как' in t or 'поскольку' in t),
            int('например' in t[:28]),int(':' in s),int('?' in s),int('«' in s or '"' in s),int('*' in s),
            int('—' in s),int('(' in s),s.count('\n'),s.count(','),s.count(';'),s.count('.'),
            s.count(' '),sum(c.isupper() for c in s)/max(1,len(s)))

def _static(s,doc,rows,lm,links):
    src,words,roots,pre,seq,dc,db,dt,anchors,before,after,signs,parts=doc
    n=len(rows)
    m=len(seq)
    lengths=len(s)
    fw=set()
    all_terms=set()
    seen=set()
    top={}
    win={}
    exact=same=stemmed=prefix=content=cs=ce=0
    missing=run=best=maxgap=0
    absent=digits=absent_name=names=neg=scope=0
    upper=alpha=rare=common=0
    first=last=delta=0
    n2=n3=match=0
    tail=0
    previous=-1000
    for i,(x,tok,link) in enumerate(zip(rows,lm,links)):
        word,root,h,keep,num,cap=x
        present=bool(tok[5])
        raw=word in words
        all_terms.add(root)
        exact+=raw
        same+=present
        n2+=tok[6]>0 and i>0
        n3+=tok[7]>0 and i>1
        run=run+1 if i and tok[6] else int(present)
        best=max(run,best)
        neg+=word in _NEG
        scope+=word in _SCOPE
        alpha+=len(word)>7
        if not keep:continue
        content+=1
        upper+=cap
        names+=bool(cap and i)
        digits+=num
        absent+=bool(num and not raw)
        absent_name+=bool(cap and i and not present)
        j,g=link
        fw.add(root)
        cs+=raw
        prefix+=word[:4] in pre
        if root in roots:
            stemmed+=1
            seen.add(root)
            rare+=roots[root]==1
            common+=roots[root]>2
            top[g]=top.get(g,0)+1
            wi=j//30
            win[wi]=win.get(wi,0)+1
            match+=int(0<j-previous<=7)
            previous=j
            tail=0
            delta+=max(j,0)
            first+=i*2<n
            last+=i*2>=n
            ce+=i<4
        else:
            tail+=1
            maxgap=max(tail,maxgap)
            missing+=1
    u=max(1,content)
    v=max(1,len(fw))
    z=max(1,stemmed)
    concentration=max(top.values(),default=0)
    window=max(win.values(),default=0)
    return (math.log1p(m),math.log1p(len(src)),math.log1p(n),math.log1p(lengths),n/max(m,1),
          lengths/max(len(src),1),lengths/n,n,content,content/n,alpha/n,len(fw),len(fw)/u,len(all_terms)/n,
          len(seen),len(seen)/v, len(seen)/max(1,len(roots)),len(fw)-len(seen),
          exact/n,same/n,cs/u,stemmed/u,prefix/u,(stemmed-cs)/u,(prefix-stemmed)/u,missing,rare,common,
          rare/u,common/u,first/u,last/u,(last-first)/u,ce,
          digits,absent,absent/max(1,digits),digits/n,names,absent_name,absent_name/max(1,names),names/n,upper/n,
          n2/max(1,n-1),n3/max(1,n-2),n2,n3,n2/max(1,same),best,best/n,maxgap,maxgap/u,
          len(top),len(top)/u,concentration,concentration/u,concentration/z,window,window/u,window/z,
          match/u,match/z,delta/(max(m,1)*z),math.log1p(parts),parts/max(1,m),
          signs/max(1,m),neg,scope,neg/n,int(neg>0 and signs==0),absent+absent_name,absent+missing+absent_name)+_cues(s)

def _averaged(rows):
    # Pooled moments are part of the detector, including on short requests.
    n=len(rows)
    out=[]
    for x in zip(*rows):
        mean=sum(x)/n
        out.extend((mean,min(x),max(x),sum(t*t for t in x)/n-mean*mean,x[0],x[-1]))
    return tuple(out)

def _fixed(xs):
    return tuple(round(max(-2000.,min(2000.,x))*4096) for x in xs)

def prepare(a,d):
    """Streaming request-local preprocessing. Returns no document identifiers."""
    cache={}
    doc=_doc(d,cache)
    src=doc[0]
    copied=a.strip() in src
    literal=set()
    if not copied:
        for loc,us in _segments(src):
            for l,r in us:
                literal.add(src[loc[l][0]:loc[r-1][1]])
    history=[{},{},0,-1,-1]
    for loc,us in _segments(a):
        rows=[_norm(x,cache) for _,_,x in loc]
        lm,links=_next_counts(doc,rows,history)
        n=len(rows)
        whole=a[loc[0][0]:loc[-1][1]]
        total=_static(whole,doc,rows,lm,links)
        units=[]
        bounds=[]
        for i,(l,r) in enumerate(us):
            start=loc[l][0]
            end=loc[r-1][1]
            s=a[start:end]
            direct=copied or s in literal
            u=total if r-l==n else _static(s,doc,rows[l:r],lm[l:r],links[l:r])
            units.append((l,r,start,end-1,direct))
            bounds.append(u)
        extra=(len(units),sum(u[4] for u in units),sum(r-l for l,r,_,_,c in units if c)/n,
               max(r-l for l,r,_,_,_ in units)/n,min(r-l for l,r,_,_,_ in units)/n)
        # Heterogeneity of support is informative even for the block model.
        for j in (15,18,21,25,35,39,43,44,51,56,66,72,73,74,75):
            values=[x[j] for x in bounds]
            extra+=(min(values),max(values),sum(values)/len(values),values[-1]-values[0])
        yield dict(bounds=units,coords=[(l,r-1) for l,r,_ in loc],lm=lm,
                   block=_fixed(total+extra),local=[_fixed(u) for u in bounds])

def matrix(block,theta):
    channels_t=channels(block['lm'],theta)
    n=len(channels_t)
    g=_averaged(channels_t)
    v=block['block']+_fixed(g)
    local=[]
    for i,(l,r,start,end,direct) in enumerate(block['bounds']):
        f=g if r-l==n else _averaged(channels_t[l:r])
        props=(i,l/n,r/n,(r-l)/n,int(i==0),int(r==n),int(direct))
        local.append(block['local'][i]+_fixed(props+f+tuple(x-y for x,y in zip(f,g)))+v)
    return v,local,channels_t

def forest(trees,vector):
    a=b=0
    for nodes in trees:
        i=0
        while True:
            key,cut,j=nodes[i]
            if key<0:
                a+=cut
                b+=j
                break
            if vector[key]<=cut:
                i+=1
            else:
                i=j
    scale=len(trees)*1000000
    return a/scale,b/scale

def linear(reg,vector):
    mu,inverse,coef=reg
    x=[max(-4.,min(4.,(t-m)*q)) for t,m,q in zip(vector,mu,inverse)]
    # The exponential argument is bounded for robustness on long inputs.
    a=[]
    for w in coef:
        z=w[-1]+sum(v*y for v,y in zip(w,x))
        a.append(1./(1.+math.exp(-max(-40.,min(40.,z)))))
    return a

def predict(block,model):
    features,units,tok=matrix(block,model['theta'])
    predictions={}
    if 'E' in model:
        g,l=model['E']
        a,b=forest(g,features)
        predictions['E']=(a,b,tuple(forest(l,x)[0] for x in units))
    if 'R' in model:
        g,l=model['R']
        a,b=linear(g,features)
        predictions['R']=(a,b,tuple(linear(l,x)[0] for x in units))
    if 'R' in model and 'E' in model:
        a,b,l=predictions['E']
        x,y,u=predictions['R']
        predictions['X']=((a+x)*.5,(b+y)*.5,tuple(.5*(p+q) for p,q in zip(l,u)))
    return predictions,tok

def risks(pred):
    p,d,local=pred
    return (p,.5*(p+d),d),(local,tuple(.5*(x+d) for x in local),tuple(.25*(3*x+p) for x in local))

def regions(bounds,values,cut):
    """Local, best contiguous, per-evidence-run envelope and best total gain."""
    marked=[]
    prior=False
    for i,(u,v) in enumerate(zip(bounds,values)):
        chosen=not u[4] and v>=cut
        if chosen:
            if prior:marked[-1][1]=i
            else:marked.append([i,i])
        prior=chosen
    if not marked:return ((),(),(),())
    active=None
    envelope=[]
    best=None
    best0=None
    best0range=None
    start_run=None
    current=0.
    # Use direct additions instead of cancellation between two long prefixes.
    for left,right in marked:
        dense=sum((bounds[k][1]-bounds[k][0])*(values[k]-cut) for k in range(left,right+1))
        key=(dense,bounds[right][1]-bounds[left][0],-left)
        if best0 is None or key>best0:
            best0=key
            best0range=(left,right)
        if active is None or any(bounds[k][4] for k in range(active+1,left)):
            envelope.append([left,right])
            current=dense
            start_run=left
        else:
            envelope[-1][1]=right
            gap=sum((bounds[k][1]-bounds[k][0])*(values[k]-cut) for k in range(active+1,left))
            if current+gap<0:
                current=dense
                start_run=left
            else:
                current+=gap+dense
        active=right
        key=(current,bounds[right][1]-bounds[start_run][0],-start_run)
        if best is None or key>best:
            best=key
            optimum=(start_run,right)
    return tuple(map(tuple,marked)),(best0range,),tuple(map(tuple,envelope)),(optimum,)

def offsets(bounds,regions):
    return tuple((bounds[l][2],bounds[r][3]) for l,r in regions)

def decide(bounds,predictions,recipe):
    name,gate,mode,cut,threshold,policy=recipe
    gs,ls=risks(predictions[name])
    if gs[gate]<cut:return ()
    return offsets(bounds,regions(bounds,ls[mode],threshold)[policy])

