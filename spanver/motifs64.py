"""XW. Fixed grammatical alphabet and local context likelihoods. Standard library only."""
from .entry63 import _lib_ground as ground
from .xm64 import clean_document
from collections import Counter
import math

# Grammatical classes use small closed lists, followed by broad ending patterns.
# No document-specific or corpus-derived word set is kept beyond one call.
_FUNCTION = (
    'не ни нет без нельзя ничего никогда никто нигде ничто никакой',
    'и да также тоже причем притом еще кроме вместе',
    'или либо то иначе',
    'а но зато однако хотя несмотря же все-таки напротив впрочем',
    'что чтоб чтобы как будто словно чем нежели поскольку ибо когда пока после',
    'потому поэтому следовательно значит ведь так из-за благодаря вследствие',
    'если бы б коли раз вдруг пусть лишь только даже',
    'кто где откуда куда почему какой какая какое какие которому которого которой которые который которая которое чей чья чье чьи сколько',
    'можно нужно возможно надо следует должен должна должны должно может могут мог могло могла могли скорее вероятно обычно',
    'быть был была было были будет будут есть является являются являлся являлась стало станет стал стали',
    'все вся весь каждого каждый каждая каждое любое любой любые некоторые другие другой иной много мало несколько часть более менее почти всегда часто достаточно больше меньше',
    'я мы вы ты он она оно они его их ее него нее них мне ему ей себя собой свой свои своя наш наши мой моя ваш нам вам нас вас им',
    'этот эту это эти этим этих этого эта такая такой таких сам сами самая самое самый та те тот тем тех того таким',
    'вот уже ли уж совсем именно прямо едва особо особенно вообще всего вовсе',
    'в во на при под над между перед через среди около внутри рядом возле',
    'из от до к ко за по для со с у из-под',
    'согласно относительно помимо против независимо вокруг ради',
    'об обо о про вместо вне',
    'тогда теперь сейчас ранее далее потом прежде здесь там туда тут снова однажды иногда',
)
# Earlier classes prevail for ambiguous grammatical functions.
_FUNCTION_ID={token:i+1 for i in range(len(_FUNCTION)-1,-1,-1) for token in _FUNCTION[i].split()}
_ENDING=(
    (31,('ться','тся','лся','лась','лись','лось','емся','ются','ятся','ишься')),
    (20,('ать','ять','ить','еть','уть','ыть','оть','сти','ечь')),
    (21,('ала','яли','или','ило','али','яла','ыла','ела','ели','ыло','ало','ила','ыли','ал','ил','ыл','ял')),
    (23,('енные','енный','енная','енное','енных','енного','анным','анные','анный','анная','ющее','ющие','ющий','ющего','вший','вшая','ено','аны','ана','ано')),
    (24,('ая','яя','ые','ие','ую','юю','ыми','ими','ому','ему','его','ого','ой','ый','ий','их','ых','ей')),
    (22,('ают','уют','еют','ят','ает','ует','яет','ешь','ите','ете','им','ит','ет','ут','ют','ат')),
    (25,('ости','ость','ство','ства','ние','ния','нии','нию','ний','ением','ция','ции','цию','ций','изм','ист')),
    (26,('ами','ями','ах','ях','ам','ям','ов','ев')),
    (27,('ом','ем','ием','ью','ою','ею')),
    (28,('у','ю','е','э')),
    (29,('о','а','я','и','ы')),
)
COARSE=(0,1,1,1,1,2,2,2,2,3,3,3,2,2,3,4,4,4,4,3,5,5,5,6,6,7,7,7,7,7,7,5)
# Each tuple specifies (number of conditioning cells, outcomes, fallback table).
LAYOUT=((1,32,None),(1,5,None),(5,32,0),(9,32,0),(9,32,0),(32,5,1),(36,5,1))
TASKS=('E','T','W','L','U','V')

def role(word):
    surface=word[0]
    if not surface or word[4] or any(ch.isdigit() for ch in surface) or not any(ch.isalpha() for ch in surface):
        return 0
    fixed=_FUNCTION_ID.get(surface)
    if fixed is not None:return fixed
    if len(surface)>2:
        for label,endings in _ENDING:
            if surface.endswith(endings):return label
    return 30

def clip(x,limit):
    return max(-limit,min(limit,x))

def _marginal(count,n,role_id,hold):
    return (count[role_id]-hold+4./32.)/(n-hold+4.)

def _next(count,pair,left,r,prior,hold):
    return (pair[left,r]-hold+8.*prior)/(count[left]-hold+8.)

def _classes(roles,bounds):
    left=[];right=[]
    for a,b,*_ in bounds:
        n=b-a
        assert n>0 and len(left)==a
        left.extend([8]+[COARSE[r] for r in roles[a:b-1]])
        right.extend([COARSE[r] for r in roles[a+1:b]]+[8])
    assert len(left)==len(right)==len(roles)
    return left,right

class Source:
    """Within-request counts only. No persistent caches and no external dependencies."""
    __slots__=('exact','roots','pairs','n','role_count','prev','joint')
    def __init__(self,doc):
        self.exact=set();self.roots=set();self.pairs=set();self.n=0
        self.role_count=Counter();self.prev=Counter();self.joint=Counter()
        cache={}
        for loc,units in ground._segments(clean_document(doc)):
            words=tuple(ground._norm(t,cache) for _,_,t in loc)
            roles=[role(t) for t in words]
            left,_=_classes(roles,units)
            for j,(w,r,p) in enumerate(zip(words,roles,left,strict=True)):
                if r:
                    self.exact.add(w[0])
                    self.roots.add(w[1])
                    if p!=8 and j and roles[j-1]:
                        self.pairs.add((words[j-1][0],w[0]))
                self.role_count[r]+=1
                self.prev[p]+=1
                self.joint[p,r]+=1
                self.n+=1

def describe(pair,source):
    block,words=pair
    n=len(words)
    coords=tuple(block['coords'])
    roles=tuple(role(w) for w in words)
    left,right=_classes(roles,block['bounds'])
    support=[]
    for j,(w,r) in enumerate(zip(words,roles,strict=True)):
        surface,root=w[:2]
        if not r:state=4
        elif surface in source.exact:
            linked=(left[j]!=8 and (words[j-1][0],surface) in source.pairs) or (
                     right[j]!=8 and (surface,words[j+1][0]) in source.pairs)
            state=0 if linked else 1
        else:
            state=2 if root and root in source.roots else 3
        support.append(state)
    cr=Counter(roles)
    cp=Counter(left)
    cj=Counter(zip(left,roles))
    events=[];relative=[]
    for j,(r,s,l,h) in enumerate(zip(roles,support,left,right,strict=True)):
        a=5 if l==8 else support[j-1]
        b=5 if h==8 else support[j+1]
        events.append((r,s,32*s+r,32*l+r,32*h+r,5*r+s,5*(6*a+b)+s))
        if not r:
            relative.append((0.,0.))
            continue
        pd=_marginal(source.role_count,source.n,r,0)
        pa=_marginal(cr,n,r,1)
        qd=_next(source.prev,source.joint,l,r,pd,0)
        qa=_next(cp,cj,l,r,pa,1)
        relative.append((clip(math.log(pa/pd),4.),clip(math.log(qa/qd),4.)))
    return tuple(events),tuple(relative),coords

def observations(story,laws,names):
    """Compute the two log evidence channels on the frozen small alphabet."""
    events=story[0]
    result={}
    for key in names:
        r0,s0,rs,rl,rr,sr,sp=laws[key]
        a=[];b=[]
        for r,s,ir,il,ih,isr,isp in events:
            if r:
                a.append((r0[r]+2*rs[ir]+rl[il]+rr[ih])/10240.)
                b.append((s0[s]+2*sr[isr]+sp[isp])/8192.)
            else:
                a.append(0.)
                b.append(0.)
        result[key]=(a,b)
    return result

def _avg(v):
    return math.fsum(v)/len(v) if v else 0.

def _diff(v,mask):
    return _avg([x for x,t in zip(v,mask) if t])-_avg([x for x,t in zip(v,mask) if not t])

def _pooled(v,weak):
    n=len(v)
    k=(n+2)//3
    u=_avg(v);sd=math.sqrt(max(0.,_avg([(x-u)**2 for x in v])))
    m=min(n,5)
    windows=[math.fsum(v[i:i+m])/m for i in range(n-m+1)]
    return (u,u*math.sqrt(n),sd,max(windows)-u,min(windows)-u,_avg(v[:k]),_avg(v[-k:]),_diff(v,weak))

def _q(values):
    return tuple(int(round(4096.*x)) for x in values)

def direct(observation):
    a,b=observation['E']
    return .5*(math.fsum(a)+math.fsum(b))/math.sqrt(len(a))

def features(story,obs,gate,keys):
    # No hidden statistical fitting on the current batch.
    events,relative,_=story
    n=len(events)
    roles=[COARSE[t[0]] for t in events]
    raw=[t[1] for t in events]
    weak=[s in (2,3) for s in raw]
    unknown=[s==3 for s in raw]
    word=[t[0] for t in relative]
    pair=[t[1] for t in relative]
    language=[]
    structural=[]
    for name in ('E','T'):
        a,b=obs[name]
        language.extend(_pooled(a,weak))
        structural.extend(_pooled(b,weak))
    for values in (word,pair):
        language.extend((_avg(values),_diff(values,weak),_avg([abs(x) for x in values]),
                        _avg([max(0.,x) for x in values])))
    for mask in ((1,2,3,4),(5,),(6,),(7,)):
        flags=[r in mask for r in roles]
        # Smoothed contrast between weak support of a role and all other roles.
        mass=sum(flags)
        bad=sum(x and y for x,y in zip(flags,weak))
        novel=sum(x and y for x,y in zip(flags,unknown))
        structural.extend(((bad+2.*_avg(weak))/(mass+2.)-_avg(weak),
                           (novel+2.*_avg(unknown))/(mass+2.)-_avg(unknown),bad/n))
    t=clip((gate-.70)*4.,1.)
    interactions=[]
    for k in ('E','T'):
        a,b=obs[k]
        interactions.extend((_avg(a)*t,_avg(b)*t,_avg([x*y for x,y in zip(a,b)]),
                             _avg([x*v for x,v in zip(a,pair)]),_avg([x*v for x,v in zip(b,word)])))
    table={}
    if 'A' in keys:table['A']=_q(language)
    if 'B' in keys:table['B']=_q(structural)
    if 'J' in keys or 'H' in keys:table['J']=_q(language+structural+interactions)
    if 'W' in keys:
        aw,bw=obs['W']
        joint=[.4*a+.6*b for a,b in zip(aw,bw)]
        width=[*_pooled(aw,weak),*_pooled(bw,weak),_avg(word),_avg(pair),
               _diff(word,weak),_diff(pair,weak),_avg([x*y for x,y in zip(joint,pair)])]
        for name in ('E','T'):
            for v in obs[name]:
                center=_avg(v)
                width.extend((center,max(v)-min(v),_avg([abs(e-center) for e in v]),_diff(v,weak)))
        table['W']=_q(width)
    return table

def local(obs):
    def combine(key):
        a,b=obs[key]
        return [.4*x+.6*y for x,y in zip(a,b)]
    t=combine('T')
    l=combine('L')
    value=[.55*x+.45*y for x,y in zip(t,l)]
    avg=_avg(value)
    return [v-avg for v in value],combine('U'),combine('V')
