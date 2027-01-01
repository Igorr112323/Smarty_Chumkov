"""Per-input evidence retrieval. No fitted parameters, IDs or cross-input state."""
import re,math
from collections import Counter

WORD=re.compile(r'\d+(?:[.,]\d+)?|[^\W\d_]+',re.UNICODE)
SPACE=re.compile(r'\S+')
END=re.compile(r'[.!?…;]+[»"\')\]]*(?=\s|$)|[\r\n]+')
SHORT=set('г гг т д др п ст стр тыс млн млрд ч напр проф им обл рис ул пр в н руб см гл тел тд тп б кв р'.split())
STOP=set('не без и или как что который этого в а на к со у из но то ее его он она это за для по с о так об от бы же во был была будут при еще до тем чем да потому только также под из-за через когда может все они том нет если есть их этой на для те'.split())
POL=set('не без нет ни никто ничто нельзя кроме запрещено никогда отсутствует отнюдь невозможно'.split())
BOUND=set('только лишь всегда кроме каждый все обязательно минимум максимум ровно любой один единственный должно нужно иногда часто редко до после раньше более меньше выше ниже от больше во всех'.split())
TIME=set('сегодня завтра вчера год году день дней месяца месяц месяцев году лет года годы прошлом будущем следующий следующего февраля января марта апреля мая июня июля августа сентября октября ноября декабря'.split())
def units(s,cap,wide=0):
    parts=[]
    def push(i,j):
        while i<j and s[i].isspace():i+=1
        while i<j and s[j-1].isspace():j-=1
        while wide and j-i>wide:
            mid=s.rfind(' ',i+wide//2,i+wide)
            k=(i+wide if mid<0 else mid)
            parts.append((i,k-1));i=k
            while i<j and s[i].isspace():i+=1
        if j>i:parts.append((i,j-1))
    left=0
    for m in END.finditer(s):
        start,end=m.span()
        if m[0]=='.' and end<len(s) and s[end]not in '\r\n':
            pat=re.search(r'(\w+)$',s[max(start-11,0):start])
            if pat:
                u=pat[1]
                if u.lower()in SHORT or (len(u)==1 and u.isupper()):continue
                if u.isdigit()and start-left<=3:continue
        push(left,end);left=end
    push(left,len(s))
    if cap and len(parts)>cap:
        n=len(parts)
        if n>cap*3:
            parts=[(parts[i*n//(cap*3)][0],parts[(i+1)*n//(cap*3)-1][1])for i in range(cap*3)]
        while len(parts)>cap:
            j=min(range(len(parts)-1),key=lambda i:parts[i+1][1]-parts[i][0])
            parts[j:j+2]=[(parts[j][0],parts[j+1][1])]
    return parts
def normalized(t):return t.casefold().replace('ё','е').replace(',','.')
def root(w):
    if w and w[0].isdigit():return w
    return w[:max(3,min(6,len(w)-2))]
class Text:
    __slots__=('s','w','stem','all','keys','names','num','grams','bi','pol','bound','time','ordered')
    def __init__(self,s):
        self.s=s
        raw=WORD.findall(s)
        self.w=[normalized(x)for x in raw]
        self.stem=[root(x)for x in self.w]
        self.all=set(self.w)
        self.keys={b for a,b in zip(self.w,self.stem)if a not in STOP and(len(a)>2 or a.isdigit())} or set(self.stem)
        self.num={x for x in self.all if x[0].isdigit()}
        self.names={r for v,r in zip(raw,self.stem)if len(v)>2 and v[0].isupper()and normalized(v)not in STOP}
        self.grams={u[i:i+3]for u in self.w if len(u)>=3 for i in range(len(u)-2)}
        self.bi=set(zip(self.stem,self.stem[1:]));self.pol=self.all&POL
        self.bound=self.all&BOUND;self.time=self.all&TIME
        self.ordered=' '+' '.join(self.stem)+' '
def rat(a,b):return a/max(1,b)
def cov(x,y):return rat(len(x&y),len(x))
def novel(x,y):return math.log1p(len(x-y))
def novelty(a,d):
    return [novel(a.all,d.all),novel(a.keys,d.keys),novel(a.names,set(d.stem)),novel(a.num,d.num),
        novel(a.pol,d.pol),novel(a.bound,d.bound),novel(a.time,d.time),float(bool(a.pol)!=bool(d.pol)),
        float(bool(a.num)and bool(d.num)and not (a.num&d.num)),cov(a.all,d.all),cov(a.bi,d.bi),
        cov(a.keys,d.keys),cov(a.grams,d.grams),float(a.ordered in d.ordered)]
def sequence(a,d):
    active={};longest=0;covered=0;last=-1;ordered=0
    at={}
    for i,x in enumerate(d.stem):at.setdefault(x,[]).append(i)
    for x in a.stem:
        occ=at.get(x,())
        active={j:1+active.get(j-1,0)for j in occ}
        if active:longest=max(longest,max(active.values()));covered+=1
        for k in occ:
            if k>last:last=k;ordered+=1;break
    n=len(a.stem)
    return [rat(x,n)for x in (longest,covered,ordered)]
def retrieve(ans,doc,segments):
    df=Counter(x for d in segments for x in d.keys)
    n=len(segments)
    weights={x:1+math.log((1+n)/(1+df[x]))for x in sorted(ans.keys)}
    z=sum(weights.values())or 1
    def score(d):
        ov=ans.keys&d.keys
        return (sum(weights[x]for x in sorted(ov))/z +.8*cov(ans.grams,d.grams)+.6*cov(ans.all,d.all)
            +.35*cov(ans.bi,d.bi)+.25*cov(ans.num,d.num)+.2*cov(ans.names,d.keys)+.3*rat(len(ov),len(d.keys)))
    scores=[score(d)for d in segments]
    rank=sorted(range(n),key=lambda j:(-scores[j],j))
    j=rank[0];best=segments[j]
    around=Text(' '.join(p.s for p in segments[max(0,j-1):j+2]))
    joined=Text(' '.join(segments[i].s for i in sorted(rank[:3])))
    # No IDF is learned from other documents.
    prior=[scores[j],scores[j]-scores[rank[min(1,n-1)]],rat(j,n-1),rat(sum(v>=scores[j]*.8 for v in scores),n)]
    stats=[math.log1p(x)for x in (len(ans.s),len(ans.w),len(ans.keys),len(ans.names),len(ans.num),len(ans.pol),
                len(ans.bound),len(ans.time),len(doc.w),n)]+[rat(len(ans.all),len(ans.w)),rat(len(ans.w),len(doc.w)),
            float(ans.s.strip().casefold()in doc.s.casefold()),rat(sum(weights[x]for x in sorted(ans.keys)if df[x]==0),z)]
    for d in (doc,best,joined):stats+=novelty(ans,d)
    return (best.s,around.s,joined.s),stats+prior+sequence(ans,best)
def layers(a,d):
    if not a.strip()or not d.strip()or len(a)>2500 or len(d)>24000:return []
    spans=units(a,16)
    seg=[Text(d[l:r+1])for l,r in units(d,0,420)]
    if not spans or not seg:return []
    doc=Text(d)
    rows=[]
    zones=[(spans[0][0],spans[-1][1])]+spans
    for i,(l,r) in enumerate(zones):
        claim=Text(a[l:r+1])
        facts,stats=retrieve(claim,doc,seg)
        feats=stats+[math.log1p(len(spans)),float(i==1),float(i==len(spans)),l/len(a),(r+1)/len(a),(r+1-l)/len(a)]
        assert len(feats)==69 and all(math.isfinite(v)for v in feats)
        rows.append(((l,r),claim.s,facts,feats))
    return rows
