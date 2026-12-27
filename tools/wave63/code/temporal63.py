"""AF. Orient the arguments of explicitly connected statements."""
import re
import math
import facts63 as ft
import scope63 as sc
import proof63 as proof
import reach63 as q
import resolve63 as res
import residual63 as rs
import dual63 as du
import ground63 as src

_BEFORE=re.compile(r'\b(?:до\s+того\s+как|прежде\s+чем|раньше|ранее|предшеств\w*|до)\b',re.I)
_AFTER=re.compile(r'\b(?:после\s+того\s+как|после|позже|позднее|вслед\s+за)\b',re.I)
_THEN=re.compile(r'\b(?:после\s+чего|а\s+затем|и\s+только\s+потом|и\s+потом|затем|впоследствии)\b',re.I)
_FIRST=re.compile(r'^\s*(?:сначала|сперва|вначале|первоначально)\s+',re.I)
_WHO=re.compile(r'\b(?:утвержда\w*|сообщ\w*|заяви\w*|сказа\w*|рассказа\w*|уточни\w*|добави\w*|объяви\w*|поясни\w*|подтверди\w*|написа\w*|обвини\w*|завери\w*|отмети\w*|счита\w+|предполож\w+|комментир\w+)\b',re.I)
_INDIRECT=re.compile(r'^\s*(?:по\s+(?:оценк\w*|сообщен\w*|мнени\w*|словам|данным|сведени\w*)|согласно)\s+([^,;:]{1,96})[,;:]',re.I)
_TRANSFER=re.compile(r'\b(?:перед\w*|направ\w*|перев[её]л\w*|перевела|выда\w*|отправ\w*|уплат\w*|перечисл\w*|наград\w*|выкуп\w*|продал\w*|назнач\w*)\b',re.I)
_LIMIT=re.compile(r'\b(?:не\s+(?:ранее|позже|позднее|раньше)|в\s+срок\s+до|до\s+\d+|от\s+\d+|с\s+\d+)\b',re.I)
_PAIR=re.compile(r'\b(?:с|от)\s+([+-]?\d[\d.,]*)\s+(?:до|на|к)\s+([+-]?\d[\d.,]*)',re.I)
_ACTIONS=(
    ('раст','вырос','увелич','подня','повыс','расшир','улучш','прирост','превыс','укреп','возрос','рост'),
    ('сократи','пада','паден','упал','сниз','сниж','уменьш','умень','опуст','пониз','ухудш','спад','сокращ'),
    ('откры','начал','начат','запуст','введ','ввел','ввод','созда'),
    ('закры','заверш','отмени','отмене','останов','прекрат','приостанов'),
    ('поддерж','одобр','утверд','утвержд','приня','подпис','разреш','согласова','согласие','подтвержд','выигр','побед'),
    ('отказ','отклон','запрет','запреще','оспор','опроверг','отриц','возраз','проигр','поражен'))
_POLAR=re.compile(r'\b(?:'+ '|'.join(z for group in _ACTIONS for z in group) +r')\w*\b',re.I)
def lex(t,cache):
    terms,numbers,*_=ft.parse(t,cache,False)
    return terms|set(numbers)
def oriented(text,cache):
    # A then B, A before B and B after A have the same directed edge.
    s=_FIRST.sub('',text)
    order=()
    kind=_THEN.search(s)
    forward=True
    if not kind and not _LIMIT.search(s):
        x=_BEFORE.search(s);y=_AFTER.search(s)
        if bool(x)!=bool(y):kind=x or y;forward=bool(x)
    if kind:
        if kind.start()<=2:
            i=s.find(',',kind.end())
            if i>=0:
                a=lex(s[kind.end():i],cache)
                b=lex(s[i+1:],cache)
                if a and b:order=(b,a) if forward else (a,b)
        else:
            a=lex(s[:kind.start()],cache);b=lex(s[kind.end():],cache)
            if a and b:order=(a,b) if forward else (b,a)
    speaker=frozenset()
    content=frozenset()
    m=_INDIRECT.search(s)
    v=_WHO.search(s)
    if m:
        speaker=lex(m[1],cache)
        content=lex(s[m.end():],cache)
    elif v and v.start():
        speaker=lex(s[:v.start()],cache)
        content=lex(s[v.end():],cache)
    s=s.lower().replace('ё','е')
    polar=set()
    for hit in _POLAR.finditer(s):
        i=next((j for j,g in enumerate(_ACTIONS) if hit[0].startswith(g)),None)
        if i is not None:polar.add(i)
    match=_PAIR.search(s)
    amounts=tuple(ft.number(a.strip('.,'),0) for a in match.groups()) if match else ()
    return order,speaker,content,polar,amounts,bool(_TRANSFER.search(s))
def near(u,v):
    return bool(u and v and (3*len(u&v)>=2*max(len(u),len(v)) or min(len(u),len(v))>=2 and (u<=v or v<=u)))
def graph(a,b,x,y,tag,level):
    va,na,ca,op,ma,act=x
    vb,nb,cb,other,mb,act2=y
    overlap=len(a[0]&b[0])
    same=set(a[1])<=set(b[1])
    if not overlap:return tag,level
    if va and vb:
        forward=near(va[0],vb[0]) and near(va[1],vb[1])
        reverse=near(va[0],vb[1]) and near(va[1],vb[0])
        if reverse and not forward:return 'temporal',3
        if forward and not reverse and same and a[4]==b[4] and not (a[3]^b[3])-{'earlier','later'}:return '=',4
    if na and nb and ca and cb and near(ca,cb) and not na&nb and len(na)<=3 and len(nb)<=3:
        return 'entity',3
    if ma and mb and ma!=mb and (ma==mb[::-1] or overlap>=2):return 'number',3
    if act and act2 and same and a[2]==b[2] and len(a[2])>=2:
        left=proof.live_roles(a[5],a[2]);right=proof.live_roles(b[5],b[2])
        if left==right[::-1] and left!=right:return 'contradiction',3
    if len(op)==len(other)==1 and (next(iter(op))^1) in other:
        if max(len(a[0]),len(b[0]))-overlap<=1 and ('neg' in a[3])==('neg' in b[3]):
            return 'contradiction',3
    return tag,level

class Context(proof.Context):
    def __init__(self,text):
        super().__init__(text)
        self.frames={}
    def aligned(self,x):
        hits={}
        words=x[0][0]|set(x[0][1])
        for _,term in sorted((len(self.by[v]),v) for v in words if self.by.get(v))[:7]:
            for j in self.by[term]:hits[j]=hits.get(j,0)+1
        for j in sorted(hits,key=lambda i:(-hits[i],i))[:7]:
            record=self.frames.get(j)
            if record is None:
                t=self.raw[j]
                record=(self.docs[j] or sc.directional(t,self.cache),proof.flags(t),oriented(t,self.cache))
                if len(self.frames)<4096:self.frames[j]=record
            yield record
    def match(self,text,previous):
        if text in self.literals or ft.neutral(text):return '=',4
        pair=sc.directional(text,self.cache)
        a=pair[0]
        flags=proof.flags(text);frm=oriented(text,self.cache)
        verdict='';priority=None;value=0
        for candidate,info,frame in self.aligned(pair):
            tag,v,score=sc.upper(pair,candidate)
            tag,v=proof.ensure(a,flags,candidate[0],info,tag,v,self.cache)
            tag,v=graph(a,candidate[0],frm,frame,tag,v)
            if tag=='=':return tag,4
            if tag and (priority is None or (v,score)>priority):
                priority=(v,score);verdict=tag;value=v
        novel=set(a[1])-self.nums
        covered=len(a[0]&self.words)
        missing=len(a[0])-covered
        if novel and (covered>=2 and missing<=1 or covered and not missing):
            value=max(value,2)
            if not verdict:verdict='temporal' if 'год' in a[0] else 'number'
        if missing>=2 and covered*2<=len(a[0]) and (a[6] or novel or a[2]-self.words or frm[0] or frm[3]):
            value=max(value,2 if previous else 1)
            if not verdict:verdict='unsupported_addition'
        if not a[0] and not novel:return '=',4
        return verdict,value
def statements(a,d):
    doc=src._HDR.sub('\n',d)
    if a.strip() in doc:return [(0,len(a)-1,'=',4)] if a else []
    ctx=Context(doc)
    result=[];memo={};previous=False
    for l,r in sc.regions(a):
        clause=a[l:r+1]
        key=(clause,previous)
        if key in memo:tag,v=memo[key]
        else:
            tag,v=ctx.match(clause,previous)
            if len(memo)<8192:memo[key]=tag,v
        previous=tag=='='
        result.append((l,r,tag,v))
    return result


def inputs(a,b,w,e,model):
    (bounds,m,risks,v,loc,_,events),ch=proof.inputs(a,b,w,e,model)
    total=missing=0
    for term,line in zip(w,b['lm']):
        if term[3]:
            total+=1
            missing+=not line[5]
    p=m[0];g=bool(m[3]);h=bool(m[5])
    t=max(-2.,min(0.,math.log2(max(1,sum(not u[4] for u in bounds))/3.)))
    M=missing/max(1,total)
    L=rs.style(a[bounds[0][2]:bounds[-1][3]+1])[1]
    z=risks[:3]+((risks[0]+risks[2])/2.,)
    adj=(0.,.04*g,.06*h-.05*p,.04*L+.03*g-.03*p,.06*(M-.5)+.03*h,.04*(M-.5)+.04*L)
    return (bounds,m,z,v,loc,events,t,adj),ch
def action(state,j,form,policy,on):
    b,m,_,v,loc,e,_,_=state
    raw=()
    if on:
        z=du.blend(v,loc[proof.VARIANTS[j if j<3 else 0][0]],.25) if form==1 else v
        raw=src.offsets(b,q.options(b,z,(.2,.3,.5)[form],m)[3])
    if m[1]:return res.harmonize(raw,m,0)
    if form or policy:raw=proof.agree(raw,m,e,2)
    if not policy:return res.harmonize(raw,m,0)
    if policy==1:return res.harmonize(raw,m,int(bool(m[0])))
    if m[0] and raw:
        regions=[]
        for l,r in raw:
            s=l
            for a,z,tag,_ in e:
                if tag!='=' or z<s:continue
                if a>r:break
                if s<a:
                    ends=[y for x,y,c,_ in e if c!='=' and s<=y<a]
                    if ends:regions.append((s,max(ends)))
                starts=[x for x,y,c,_ in e if c!='=' and z<x<=r]
                s=min(starts) if starts else r+1
            if s<=r:regions.append((s,r))
        raw=regions
    return res.harmonize(raw,m,1)
def decide(state,r):
    j,gamma,k,c,f,p=r
    return action(state,j,f,p,state[2][j]-gamma*state[6]+state[7][k]>=c)
