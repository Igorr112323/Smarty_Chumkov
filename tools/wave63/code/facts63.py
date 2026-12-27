"""Local fact matching with explicit argument, number and scope operators.

No learned constants or cross-request state. Character offsets refer to the input.
"""
import math
import re
import ground63 as base
import monotone63 as mon
from spanver.module import NUMBER_WORDS_DIGITS
from spanver.russian_stem import russian_stem

_SYMS=re.compile(r'(?<!\w)[+\-−]?(?:\d{1,3}(?:[ \u00a0\u202f]\d{3})+|\d+)(?:[.,]\d+)?|[^\W\d_]+(?:-[^\W\d_]+)*|[%№]',re.U)
_GROUPS=re.compile(r'[ \u00a0\u202f]')
_NUM_RE=re.compile(r'[0-9]')
_CONNECT=re.compile(r';(?:[ \t]+)?|,[ \t]+(?=(?:но|зато|а|хотя|однако|прич[её]м|при этом|тем не менее|также|кроме того|вместе с тем)\b)',re.I)
_LIST=re.compile(r'^\s*(?:[-—–*•●]\s+|[0-9]{1,3}[.)]\s+)')
_CITATION=re.compile(r'(?i)\b((?:документ|источник|текст|фрагмент|раздел|абзац)\w*)\s*(?:№\s*)?\d+(?!\d)')
_FUTURE=re.compile(r'^(?:планир|запланир|предполага|собира|предсто|ожида|намерен|проектир)')
_EXCL=re.compile(r'^(?:кажд|люб(?:ой|ая|ые|ое|ого)|всяк|единствен)')
_UNCERTAIN=re.compile(r'^(?:возможн|вероятн|предположительн|приблизительн|неизвестн|частичн|некотор|иногда|порой|отдельн)')
_FINITE=re.compile(r'(?:л(?:а|о|и)?|[её]т|[ую]т|[аи]т|[ая]т|ется|ются|ится|атся|лся|лась|лись|лось|ены|ила|или)$')
_NEG=re.compile(r'^(?:отсутств|отрица|отказ)')
_CAUSE=re.compile(r'\b(?:(?:прив[её]л(?:а|о|и)?|привод\w*)\s+к|вызв\w*|вызыв\w*|влеч\w*|повл[её]к\w*|послужил\w* причиной|стало причиной|спровоцир\w*)\b',re.I)
_REV_CAUSE=re.compile(r'\b(?:из-за|вследствие|по причине|в результате|благодаря|обуслов\w*|вызван\w*)\b',re.I)
_REV_PREFIX=re.compile(r'^\s*(?:из-за|вследствие|по причине|в результате|благодаря)\s+',re.I)
_ALIASES=(
 (re.compile(r'(?<!\w)(?:российск(?:ая|ой|ую) федераци(?:я|и|ю)|росси(?:я|и|ю|ей)|рф)(?!\w)',re.I),'AliasRU'),
 (re.compile(r'(?<!\w)(?:санкт[- ]петербург(?:а|е|у|ом)?|спб)(?!\w)',re.I),'AliasSPB'),
 (re.compile(r'(?<!\w)(?:соедин[её]нн(?:ые|ых|ым|ыми) штат(?:ы|ов|ам|ами)(?: америки)?|сша)(?!\w)',re.I),'AliasUSA'),
 (re.compile(r'(?<!\w)(?:организаци(?:я|и|ю) объедин[её]нных наций|оон)(?!\w)',re.I),'AliasUN'))
_CONNECTORS=frozenset('а и или да но зато также тоже при кроме причем более хотя если так как однако вместе затем после потому благодаря поэтому уже вновь снова все еще только'.split())
_GLUE=frozenset(('с во из на за в до что чтобы у о об обо он она оно этим эту этот такой том те эти тут случае к для его от которого которой возможно вероятно '
    'этого тех ко под что несколько согласно я именно между за же по то есть там здесь от на этом только из-за например зато тем менее '
    'это этою является являются являлся являлись был была было были есть стал станет стали стала стало относятся где который которые которые '
    'при этом как только чем не ни нет ли бы данным данным ее они их до про то также который так да же еще ее таким образом итак следовательно '
    'пример впрочем вероятно каждого также даже свою свой данная данные тот может могла мог могут о самых лишь почти '
    'все лишь другой чем без другой другие нужно').split())
_SCOPE={
    'не':'neg','нет':'neg','никак':'neg','никогда':'neg','нельзя':'ban','ни':'neg','без':'neg','никто':'neg','никакой':'neg',
    'только':'exclusive','лишь':'exclusive','исключительно':'exclusive','все':'all','всех':'all','всегда':'all','полностью':'all',
    'каждый':'all','каждая':'all','каждое':'all','часть':'some','часто':'some','несколько':'some',
    'иногда':'some','порой':'some','возможно':'maybe','вероятно':'maybe','может':'maybe','могут':'maybe','могла':'maybe','мог':'maybe',
    'должны':'require','должен':'require','обязан':'require','необходимо':'require','обязательно':'require',
    'будет':'future','будут':'future','предстоит':'future','состоится':'future','планируется':'future',
    'более':'gt','больше':'gt','выше':'gt','свыше':'gt','быстрее':'gt',
    'менее':'lt','меньше':'lt','ниже':'lt','медленнее':'lt','около':'approx','почти':'approx','примерно':'approx',
    'порядка':'approx','ровно':'exact','точно':'exact','раньше':'earlier','ранее':'earlier','позже':'later','позднее':'later',
    'минимум':'ge','максимум':'le','какминимум':'ge','какмаксимум':'le',
}
_OPPOSITE=(('gt','lt'),('gt','le'),('lt','ge'),('ge','le'),('earlier','later'))
_FAMILY=(
    (('увелич','повыш','повыс','возрос','возраст','вырос','растет','растут','рост','поднял','поднима','подъем','нараст'), '@delta',1),
    (('пониж','пониз','убыл','сниж','сниз','уменьш','сокращ','сократ','спад','упал','пада','паден','убыв'), '@delta',-1),
    (('разреш','допуска','допустим','дозвол','позвол'), '@law',1),
    (('запрещ','запрет','недопустим'), '@law',-1),
    (('одобр','утверд','утвержд','поддерж'), '@vote',1),
    (('отклон','отверг'), '@vote',-1),
    (('откры','откро','открыв'), '@door',1),
    (('закры','закро','закрыв'), '@door',-1),
    (('выигр','побед'), '@match',1),
    (('проигр','уступил'), '@match',-1),
    (('принят','принял','принима','получ'), '@transfer',1),
    (('отправ','переда','передал','сдал'), '@transfer',-1),
    (('нагрел','нагрев','греет','нагреет','нагреют'), '@heat',1),
    (('охлажд','охлад'), '@heat',-1),
    (('заверш','выполн','закончил','состоял'), '@state',1),
    (('отмен','прекрат'), '@state',-1),
    (('подтверд','подтвержд','доказа','доказан'), '@truth',1),
    (('опроверг','опроверж'), '@truth',-1),
)
_ABBR={'%':'процент','км':'километр','м':'метр','кг':'килограмм','шт':'штука','руб':'рубль','проц':'процент','гг':'год','вв':'век','лет':'год','часов':'час'}
_MULT={'тыс':3,'тысяча':3,'тысячи':3,'тысяч':3,'млн':6,'миллион':6,'миллиона':6,'миллионов':6,
       'млрд':9,'миллиард':9,'миллиарда':9,'миллиардов':9}
_HEAD=re.compile(r'^\s*(?:уточните|скажите|поясните|укажите|сообщите|пожалуйста|задайте)\b',re.I)
_NUMBER_CASE={'двух':'2','обе':'2','оба':'2','двое':'2','трое':'3','трех':'3','четырех':'4','пяти':'5','шести':'6','семи':'7','восьми':'8','девяти':'9','десяти':'10'}

def number(x,k):
    s=_GROUPS.sub('',x).replace(',','.').replace('−','-')
    sign='-' if s.startswith('-') else ''
    x,_,frac=s.lstrip('+-').partition('.')
    left=(x+frac[:k]+'0'*max(0,k-len(frac))).lstrip('0') or '0'
    right=frac[k:].rstrip('0')
    return '#'+(sign if left!='0' or right else '')+left+('.'+right if right else '')
def semantic_key(w):
    op=_SCOPE.get(w,'')
    if not op:
        if _EXCL.match(w):op='exclusive' if w.startswith('единств') else 'all'
        elif _FUTURE.match(w):op='future'
        elif _UNCERTAIN.match(w):op='some' if w.startswith(('некотор','отдельн','частичн','иногда','порой')) else 'maybe'
        elif _NEG.match(w):op='neg'
        elif w.startswith('превыш'):op='gt'
    if w in _GLUE or w in _CONNECTORS or op:return '',op,0,False
    finite=bool(_FINITE.search(w)) and not w.endswith(('сь','ся')) and len(w)>3
    for stems,k,v in _FAMILY:
        if w.startswith(stems):
            if w.startswith('рост') and w not in ('рост','роста','росту','ростом','росте'):continue
            return k,'',v,finite
    alias=_ABBR.get(w,w)
    if len(alias)==1 and not 'a'<=alias<='z':return '','',0,False
    return russian_stem(alias),'',0,finite

def parse(text,cache,relations=True):
    s=_CITATION.sub(r'\1',_LIST.sub('',text)).replace('ё','е').replace('Ё','Е')
    for pat,new in _ALIASES:s=pat.sub(new,s)
    s=s.replace('№',' ')
    raw=_SYMS.findall(s)
    words=[w.lower() for w in raw]
    roots=[]
    names=set()
    nums=[]
    pivots=[]
    ops=set()
    signs=set()
    i=0
    while i<len(words):
        w=words[i]
        index=i
        i+=1
        nxt=words[i] if i<len(words) else ''
        if w=='не':
            changed={'менее':'ge','меньше':'ge','ниже':'ge','более':'le','больше':'le','выше':'le',
                     'позднее':'le','ранее':'ge','только':'','все':'some','каждый':'some'}.get(nxt)
            if nxt.startswith('превыш'):changed='le'
            if changed is not None:
                if changed:ops.add(changed)
                i+=1
                continue
        if w=='г' and nums:w='год'
        digit=NUMBER_WORDS_DIGITS.get(w,_NUMBER_CASE.get(w,w))
        if digit[-1:].isdigit():
            k=_MULT.get(nxt,0)
            if k:i+=1
            value=number(digit,k)
            nums.append(value)
            roots.append(value)
            continue
        entry=cache.get(w)
        if entry is None:
            entry=semantic_key(w)
            if len(w)<128 and len(cache)<24000:cache[w]=entry
        r,op,sign,finite=entry
        if op:ops.add(op)
        if not r:continue
        if sign:signs.add((r,sign))
        if finite:pivots.append((len(roots),r))
        if raw[index][0].isupper() and (index or len(raw[index])>1 and (raw[index].isupper()
                or w.endswith(('ов','ова','ев','ева','ин','ина','ский','ская')) or w.startswith('alias') or
                (len(raw)>1 and raw[1][0].isupper()))):names.add(r)
        roots.append(r)
    terms=frozenset(w for w in roots if not w.startswith('#'))
    # Match two explicit event roles without treating bag-of-words as direction.
    cause=()
    if relations:
        m=_CAUSE.search(s)
        back=_REV_CAUSE.search(s) if not m else None
        if m or back and back.start()>0:
            z=m or back
            x=parse(s[:z.start()],cache,False)[0]
            y=parse(s[z.end():],cache,False)[0]
            if x and y:cause=(x,y) if m else (y,x)
        elif _REV_PREFIX.match(s):
            cause=(terms,frozenset())
    if 'ban' in ops:
        signs.add(('@law',-1))
    return terms,tuple(nums),frozenset(names),frozenset(ops),frozenset(signs),tuple(roots),tuple(pivots),cause

def causal(a,b):
    if not (a[-1] and b[-1]):return 0
    (x,y),(u,v)=a[-1],b[-1]
    if not y and not v:return 0
    if not y:return causal(b,a)
    if v:
        if x<=u and y<=v:return 1
        if x<=v and y<=u:return -1
    else:
        seq=b[5]
        if x & y or not (x|y)<=set(seq):return 0
        if max(map(seq.index,x))<min(map(seq.index,y)):return 1
        if max(map(seq.index,y))<min(map(seq.index,x)):return -1
    return 0

def crossed(a,b):
    if not a[6] or not b[6]:return False
    for i,v in a[6]:
        if not i or i==len(a[5])-1:continue
        left,right=set(a[5][:i]),set(a[5][i+1:])
        for j,k in b[6]:
            if v!=k or not j or j==len(b[5])-1:continue
            l,r=set(b[5][:j]),set(b[5][j+1:])
            if left<=r and right<=l and not (left<=l and right<=r):return True
    return False

def conflict(a,b):
    A,B=a[3],b[3]
    if any((r,-s) in b[4] for r,s in a[4]):return 'contradiction'
    if ('neg' in A)!=('neg' in B):return 'contradiction'
    if any((x in A and y in B) or (y in A and x in B) for x,y in _OPPOSITE):return 'scope'
    if (A-B)&{'exclusive','all','require','exact'} or (B-A)&{'maybe','future','approx'}:return 'scope'
    if (A-B)&{'lt','le','gt','ge'} and not B&{'lt','le','gt','ge'}:return 'scope'
    if (B-A)&{'lt','le','gt','ge'} and not A&{'lt','le','gt','ge'} and a[1]:return 'omission'
    return ''

def judge(a,b):
    """Verdict and alignment strength relative to one possible witness."""
    terms,nums,names,ops,signs,roots,pivots,_=a
    vocab,digit,actors,scopes,orientation,seq,_,_=b
    common=len(terms&vocab)
    close=(common>0 and common==len(terms) or common>=2 and common*3>=2*len(terms))
    strength=(common,-len(terms^vocab),len(names&actors))
    direction=causal(a,b)
    if direction<0:return 'contradiction',strength
    if not common and not direction:return '',strength
    changed=conflict(a,b)
    if close and changed and (len(vocab)<=3*len(terms) or common>=3):return changed,strength
    if close and crossed(a,b):return 'contradiction',strength
    num_match=set(nums)<=set(digit)
    if nums and digit and (not num_match or (len(nums)>1 and len(nums)==len(digit) and
                         nums!=digit and terms==vocab and not names)):
        if common and close and (not num_match or roots!=seq):
            return ('temporal' if 'год' in terms else 'number'),strength
    if direction and not changed and num_match:return '=',strength
    if terms<=vocab and num_match and not changed:
        if len(nums)==len(digit) and len(nums)>1 and roots!=seq and names and names==actors:
            # Both measurements must refer to the same subject.
            def bind(path):
                subj=None;out=[]
                for token in path:
                    if token in names:subj=token
                    if token.startswith('#'):out.append((subj,token))
                return sorted(out,key=repr)
            if bind(roots)!=bind(seq):return 'number',strength
        return '=',strength
    if names-actors and common and close and (actors-names or pivots) and not (names-actors)&vocab:
        return 'entity',strength
    if common>=1 and len(terms-vocab)==1 and len(vocab-terms)==1 and len(terms)<=5:
        # A copular clause may change an unnamed initial entity.
        if actors or names or common>=2 and roots[0]!=seq[0] and roots[-1]==seq[-1]:
            return 'entity',strength
    return '',strength

def split(a):
    for loc,us in base._segments(a):
        for l,r in us:
            start=loc[l][0];end=loc[r-1][1]
            for match in _CONNECT.finditer(a,start,end):
                m=match.start()+1
                if m>start and a[start:m].strip(' ,;\t'):
                    yield start,m-1
                start=match.end()
            if start<end and a[start:end].strip():yield start,end-1

def neutral(piece):
    return bool(piece.rstrip('»"\') ]').endswith('?') or _HEAD.match(piece) or
                mon.abstains(piece) or (mon._REFUSAL.search(piece) and not mon._CONTRAST.search(piece)))

class Index:
    """Posting lists are only used for unambiguous local evidence."""
    def __init__(self,d):
        self.cache={}
        self.literal=set()
        self.text=[]
        self.lines={}
        self.seen={}
        self.post={}
        self.nums=set()
        self.all=set()
        for l,r in split(d):
            t=d[l:r+1].strip()
            if t in self.literal:continue
            self.literal.add(t)
            p=parse(t,self.cache)
            j=len(self.text)
            self.text.append(t)
            if j<2048:self.lines[j]=p
            self.all.update(p[0])
            self.nums.update(p[1])
            for x in p[0]|set(p[1]):
                if x not in self.post:self.post[x]=[j]
                else:
                    line=self.post[x]
                    if line is not None:
                        if len(line)<32:line.append(j)
                        else:self.post[x]=None
    def get(self,j):
        if j in self.lines:return self.lines[j]
        row=parse(self.text[j],self.cache)
        if len(self.lines)<8192:self.lines[j]=row
        return row
    def possible(self,a):
        hits={}
        items=sorted((len(self.post[x]),x) for x in a[0]|set(a[1]) if self.post.get(x))
        for _,x in items[:6]:
            for j in self.post[x]:hits[j]=hits.get(j,0)+1
        return [self.get(j) for j in sorted(hits,key=lambda j:(-hits[j],j))[:6]]
    def verdict(self,text):
        if text in self.literal or neutral(text):return '='
        if text in self.seen:return self.seen[text]
        a=parse(text,self.cache)
        terms,nums,names,ops,signs,roots,pivots,_=a
        decision=''
        score=None
        for b in self.possible(a):
            item,key=judge(a,b)
            if item=='=':
                decision=item
                break
            if item and (score is None or key>score):
                score=key;decision=item
        if decision!='=':
            absent=terms-self.all
            novel=set(nums)-self.nums
            if decision=='entity' and not (names-self.all or names or len(terms)<=4):decision=''
            if decision in {'number','temporal'} and not novel and len(terms)>4 and score[0]*2<len(terms):
                decision=''
            if not decision and novel and terms and (terms&self.all or len(terms)>=2 or pivots):
                decision='temporal' if 'год' in terms else 'number'
            if not decision and names-self.all and len(terms)>=2 and terms&self.all and (pivots or names&self.all) and (len(terms)<=4 or len(terms&self.all)*3>=len(terms)*2):
                decision='entity'
            if not decision and (len(absent)>=2 and len(terms&self.all)*4<=len(terms)) and (pivots or names or len(terms)>=3):
                decision='unsupported_addition'
            if not decision and not terms and not novel:decision='='
        if len(self.seen)<8192:self.seen[text]=decision
        return decision

def inspect(answer,document):
    d=base._HDR.sub('\n',document)
    # Exact support need not recompute all aligned alternative explanations.
    if answer.strip() in d:return [((0,len(answer)-1),'=')] if answer else []
    source=Index(d)
    verdicts=[]
    for lo,hi in split(answer):
        text=answer[lo:hi+1]
        item=source.verdict(text)
        if (not item and verdicts and verdicts[-1][1]=='=' and not neutral(text) and
                not neutral(answer[verdicts[-1][0][0]:verdicts[-1][0][1]+1])):
            a=parse(text,source.cache)
            if a[6] and len(a[0]-source.all)>=2 and len(a[0]&source.all)*2<=len(a[0]):
                item='unsupported_addition'
        verdicts.append(((lo,hi),item))
    return verdicts

def refine(spans,events):
    """Return explicit counterexamples plus ambiguous sections retained by the detector."""
    if not events or not any(code for _,code in events):return tuple(spans)
    if not spans:return tuple(p for p,code in events if code and code!='=')
    result=[]
    owner=-1
    j=0
    for (left,right),status in events:
        if status:
            if status!='=':result.append((left,right))
            owner=-1
            continue
        while j<len(spans) and spans[j][1]<left:j+=1
        k=j
        while k<len(spans) and spans[k][0]<=right:
            l,r=spans[k]
            x,y=max(left,l),min(right,r)
            if owner==k:result[-1]=(result[-1][0],y)
            else:result.append((x,y))
            owner=k
            k+=1
    return tuple(result)

