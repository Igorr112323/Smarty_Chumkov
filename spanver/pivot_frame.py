"""A sparse perspective on construction patterns, topic shifts, and attribution."""
import re,zlib,math
from collections import Counter
from .pivot_features import TOK,normal,stem,claims,FILTER,STOP
from .pivot_local import strength
from .claim_policy import overlap
DIM=32768
def index(key):return zlib.crc32(key.encode('utf8'))%DIM
def encoded(a,d):
    ds=[{stem(normal(x)) for x in TOK.findall(t)} for _,_,t in claims(FILTER.sub(' ',d))]
    known=set().union(*ds)
    text=[];pat=[];bag=[]
    for j,(_,_,s) in enumerate(claims(a)):
        w=TOK.findall(s);u=[stem(normal(x)) for x in w]
        ids=max(ds,key=lambda r:len(r.intersection(u)),default=set())
        tags=[]
        for k,(x,y) in enumerate(zip(w,u)):
            lower=normal(x)
            role='N' if y[0].isdigit() else 'E' if x[0].isupper() and k>0 else 'W'
            if len(y)<3 or lower in STOP: role=lower
            else:role+=('+' if y in ids else '~' if y in known else '-')
            tags.append(role)
            if lower not in STOP and len(y)>3:bag.append(('g' if y in ids else 'n')+y)
        text+=['^']+u+['$']
        pat+=['^']+tags+['$']
    chunks=Counter()
    def add(group,seq):
        if not seq:return
        counts=Counter(seq);norm=math.sqrt(sum(min(3,n)**2 for n in counts.values()))
        for key,count in counts.items():
            chunks[index(group+key)]+=min(3,count)/norm
    for group,v in [('t',text),('s',pat)]:
        add(group+'1',v)
        add(group+'2',[a+'_'+b for a,b in zip(v,v[1:])])
        add(group+'3',['_'.join(t) for t in zip(v,v[1:],v[2:])])
        add(group+'^',v[:6]+v[-5:])
    add('a',bag)
    aa=' '+re.sub(r'\d+','#',re.sub(r'\s+',' ',a.casefold().replace('ё','е')))+' '
    add('c',[aa[i:i+4] for i in range(len(aa)-3)])
    return dict(chunks)
def posterior(row,head):
    intercept,weights=head
    z=intercept+sum(weights[i]*v for i,v in row.items())
    return 1./(1.+math.exp(-min(40.,max(-40.,z))))
def scores(row,heads):
    return [posterior(row,h) for h in heads]
def signal(x,p,s,fr,mode):
    err,whole,local=fr
    if mode=='style':return err-.35
    if mode=='broad':return whole-.24
    if mode=='novel':return local-.13
    q=x['phrase']
    if mode=='balance':return .5*(err-.35)+.5*(s['positive']-.35)
    if mode=='partial':return .45*(err-.35)+.55*(whole-.24)
    if mode=='agreement':return min(err-.35,s['positive']-.35)
    if mode=='explain':
        return .4*(whole-.24)+.3*(local-.13)+.3*(s['positive']-.35)-.09*(q[6]-.3)
    raise ValueError(mode)
def value(p,delta,rate,side):
    if not p['active']:return None
    if side=='restore' and p['base']:delta=0.
    if side=='protect' and p['base']:delta=min(delta,0.)
    if side=='filter' and not p['base']:delta=0.
    return p['margin']+rate*delta
