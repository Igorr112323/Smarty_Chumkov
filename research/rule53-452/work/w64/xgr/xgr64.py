"""XGR. Sequences of grammatical roles and kinds of lexical support."""
import math,itertools,zlib
from . import xgp64 as p
j=p.j;xm=p.xm;xx=p.xx;z=p.z
BASE=(0,0,1,0,1,1,2,0)
assert BASE==p.menu64()[196]
REG=(.5,4.)
COST=(0.,.20)
N=1024
PARTS=frozenset(('а и или но либо что как если чем чтобы когда где хотя так тогда это который которые которая которое '
  'он его ее они их я мы вы она этот та при этом для из без между от после в на по с к о об во до у за под над '
  'из-за потому поэтому также же уже не ни даже ли бы или есть был была были быть будет все только например '
  'тот именно более при один можно только согласно однако нет во время лишь').split())
PUNCT='.,:;!?…«»()-–—"“”[]*#'
def menu64():
    return [(-1,i,0,0,0,0,0) for i in range(7)]+list(itertools.product(
                  range(2),range(3),range(2),range(3),range(3),range(2),range(3)))
def elem(row):
    key,_,_,_,number,upper=row
    if number:return '0'
    if key in PARTS:return '/'+key
    if not key or not any(c.isalpha() for c in key):return '!'
    if upper:return 'A'
    if len(key)<3:return 's'
    return ('m' if len(key)<6 else 'l')+''.join(c for c in key[-2:] if c.isalpha())
def bucket(rows):
    v={}
    for group in rows:
        t=zlib.crc32('|'.join(group).encode())
        k=t&(N-1)
        v[k]=v.get(k,0)+(1 if t&N else -1)
    n=sum(map(abs,v.values()))
    return sorted((k,round(math.copysign(math.sqrt(abs(y)/n)*4096.,y))) for k,y in v.items() if y)
def gap(seq):
    a=5;result=[]
    for i in seq:
        result.append(str(a))
        a=1 if i else min(a+1,5)
    return result
def index(doc):
    words=set();stems=set();memo={}
    for t in xm.clean_document(doc).split():
        word,stem,*_=xx.ground._norm(t,memo)
        words.add(word);stems.add(stem)
    return words,stems
def fields(a,pair,vocab):
    b,tok=pair
    forms,roots=vocab
    n=len(tok)
    occ=['e' if t[0] in forms else 'r' if t[1] in roots else 'n' for t in tok]
    chain=[('3' if t[7] else '2' if t[6] else '1' if t[5] else '0') for t in b['lm']]
    good=[t!='n' for t in occ]
    left=gap(good);right=gap(good[::-1])[::-1]
    typ=[elem(t) for t in tok]
    start={l for l,h,*_ in b['bounds']}
    stop={h-1 for l,h,*_ in b['bounds']}
    x=[];y=[]
    def sign(ch):return ch if ch in PUNCT else '.0'
    for i,(l,r) in enumerate(b['coords']):
        h='^' if i in start else '$' if i in stop else '-'
        side='f' if i*3<n else 'b' if (n-1-i)*3<n else 'm'
        u=typ[i];v=typ[i-1] if i else '^';w=typ[i+1] if i+1<n else '$'
        lead=sign(a[l]);trail=sign(a[r])
        x.extend((('u',u),('b',v,u),('w',u,w),('t',v,u,w),('e',u,lead,trail),
                  ('p',lead,trail,h),('h',h,u),('o',side,u)))
        t=occ[i];s=occ[i-1] if i else '^';f=occ[i+1] if i+1<n else '$'
        y.extend((('s',s,t,f),('d',side,t,chain[i]),('c',u,t),('e',u,s,t,f),
             ('p',v,t,w),('m',t,chain[i],h),('g',t,left[i],right[i]),
             ('a',s,t,chain[i],trail),('k',v,u,t,chain[i])))
    x=bucket(x);y=bucket(y)
    combo=[(k+off,round(m/math.sqrt(2.))) for off,seq in [(0,x),(N,y)] for k,m in seq]
    return x,y,combo
def score(s,h):
    b,*coef=h
    return (b*4096+sum(coef[k]*x for k,x in s))/(4096.*2048.)
def prep64(doc,answer):
    parent=p.prep64(doc,answer)
    blocks=parent[0][0]
    vocab=index(doc)
    return parent,[fields(answer,pair,vocab) for pair,e in blocks]
def _profile(original,views,model):
    controls,more=original
    all7=controls+(p.decide_one(original,BASE),)
    if not more:return all7,None
    anchor,r,_,_=more
    scores=tuple(tuple(tuple(score(view,head) for head in item) for item in heads)
                 for view,heads in zip(views,model['register'],strict=True))
    return all7,(anchor,r,scores)
def generate64(a,storage,model):
    old,cols=storage
    prof,op=p.generate64(a,old,model)
    return [_profile(row,c,model) for row,c in zip(prof,cols,strict=True)],op
def decide_one(profile,recipe):
    b,k,pen,h,how,price,mode=recipe
    controls,extra=profile
    if b<0:return controls[k]
    old=controls[5+b]
    if not extra or len(old)>1:return old
    anchor,r,scores=extra
    values=scores[k][pen]
    val=round(values[3+h] if how==2 else (r if old else -r)+(1+how)*values[h],10)
    if old:return () if mode!=2 and val<-COST[price] else old
    return anchor if mode!=1 and val>COST[price] else ()
def decide64(profiles,op,recipe):
    return xm.sem_apply(sum((decide_one(p,recipe) for p in profiles),()),op)
def infer64(doc,answer,model):
    return decide64(*generate64(answer,prep64(doc,answer),model),model['recipe'])
