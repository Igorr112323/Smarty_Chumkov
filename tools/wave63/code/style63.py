"""Fixed-width lexical and delexicalized n-grams with optional export dictionary."""
import zlib
import math
import ground63 as base
import monotone63 as mon

def _add(ids,tag,val):
    ids.add(zlib.crc32((tag+val).encode('utf8')))
def phrases(a,b,word_cache=None):
    if word_cache is None:word_cache={}
    words=[]
    codes=[]
    support=[]
    for (l,r),t in zip(b['coords'],b['lm']):
        w,root,h,keep,num,cap=base._norm(a[l:r+1],word_cache)
        words.append(root if not num else '#')
        supported='3' if t[7] else '2' if t[6] else '1' if t[5] else '0'
        support.append(supported)
        if not w:code='.'
        elif num:code='#'
        elif cap:code='A'
        elif len(w)<4 or w in base._STOP:code=w
        else:code=('_'+w[-2:] if len(w)>5 else '_')
        codes.append(supported+code)
    def vector(l,r):
        word=set()
        shape=set()
        prev='^'
        for j in range(l,r):
            w=words[j]
            _add(word,'w',w)
            _add(word,'c',support[j]+w)
            _add(word,'2',prev+' '+w)
            if j==l:_add(word,'a',w)
            if j==r-1:_add(word,'z',w)
            prev=w
            tok='<'+w+'>'
            for width in (3,4):
                for i in range(len(tok)-width+1):
                    _add(word,'+',tok[i:i+width])
            for width in (1,2,3):
                if j+width<=r:
                    _add(shape,'s',' '.join(codes[j:j+width]))
            for width in (2,3,4,5):
                if j+width<=r:
                    _add(shape,'d',''.join(support[j:j+width]))
            if j==l:_add(shape,'a',codes[j])
            if j==r-1:_add(shape,'z',codes[j])
        return {'W':sorted(word),'S':sorted(shape)}
    broad=vector(0,len(words))
    return broad,[broad if r-l==len(words) else vector(l,r) for l,r,*_ in b['bounds']]

def samples(broad,local):
    return broad,[tuple(x)+tuple(v-y for v,y in zip(x,broad)) for x in local]
def linear(ids,features,model):
    mu,scale,weights,bias,terms=model
    pairs=[terms[k] for k in ids if k in terms]
    norm=math.sqrt(sum(idf*idf for idf,q in pairs))
    total=sum(idf*q for idf,q in pairs)/norm if norm else 0.
    value=sum(max(-4.,min(4.,(v-m)*s))*c for v,m,s,c in zip(features,mu,scale,weights))
    return 1./(1.+math.exp(-max(-40.,min(40.,bias+value/math.sqrt(len(features))+total))))
def estimate(x,features,tables,k):
    (global_ids,local_ids)=x
    g,u=features
    block=linear(global_ids[k],g,tables[0])
    return block,tuple(linear(ids[k],v,tables[1]) for ids,v in zip(local_ids,u))
def joint(v,w,share):
    return ((1.-share)*v[0]+share*w[0],tuple((1.-share)*x+share*y for x,y in zip(v[1],w[1])))
def predict(x,des,model):
    bounds,broad,local=des
    values={'D':mon.predict(des,{},'D')}
    xx=samples(broad,local)
    for k in ('W','S'):
        if k in model:values[k]=estimate(x,xx,model[k],k)
    if 'W' in values and 'S' in values:values['X']=joint(values['W'],values['S'],.5)
    return values
def decide(bounds,values,recipe):
    k,penalty,share,cut,mode,threshold,policy=recipe
    u,v=joint(values[k],values['D'],share)
    if u<cut:return ()
    return base.offsets(bounds,base.regions(bounds,mon.local(u,v,cut,mode),threshold)[policy])

