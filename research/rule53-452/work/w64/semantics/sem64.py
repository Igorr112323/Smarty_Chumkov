"""Conservative, source-relative checks for Russian. No data files or learning.

inspect64(doc, answer) returns ('add', start, end) for a supported conflict
with half-open Unicode offsets, ('clear', 0, 0) for a fully corroborated
answer, or ('keep', 0, 0). Features are in FEATURES64 order. This operator
is deliberately incomplete. Abstention delegates to the upstream model.
"""
import re

FEATURES64 = ('matched', 'supported', 'conflicted', 'quantity', 'direction',
              'scope', 'polarity', 'entity')
_NO = ('keep', 0, 0)
_CLEAR = ('clear', 0, 0)
_ZERO = (0.,) * 8
_MISS = (_NO, _ZERO)
_Q, _DIR, _SCOPE, _NEG, _PERSON = 1, 2, 4, 8, 16
_SCALE = 1_000_000_000
_END = re.compile(r'[\r\n]+|(?<![.!?…])[.!?…]+[»"”)]*(?=\s|$)|;|,\s+(?=(?:но|зато|однако|а|хотя|при этом|кроме того)\s)', re.I)
_ENUM = re.compile(r'(?:^|\s)(?:##\s*\d+|[0-9]{1,3}[.)]|[-*•])$')
_ABBR = frozenset('г гг т е д с стр кв млн тыс в вв руб др им см н доц проф ул р кн рис пер тел пр'.split())
_TOK = re.compile(
    r'(?<!\w)(?:\d{1,2}[./-]\d{1,2}[./-]\d{4}|\d{4}-\d{1,2}-\d{1,2})(?!\d)'
    r'|(?<!\w)[+\-−]?(?:\d{1,3}(?:[ \u00a0\u202f]\d{3})+(?!\d)|\d+)(?:[,.]\d+)?'
    r"|[^\W\d_]+(?:[-'’][^\W\d_]+)*|[%,!?—:≤≥<>=₽]", re.UNICODE)
_DIGITDATE = re.compile(r'^(\d{1,4})[./-](\d{1,2})[./-](\d{1,4})$')
_SUFFIX = re.compile(r'(?:иями|ями|ами|иях|иям|ием|его|ого|ему|ому|ыми|ими|ею|ою|ии|ие|ия|ий|ию|ых|их|ый|ая|ое|ые|ую|ей|ой|ом|ем|ам|ям|ах|ях|ов|ев|[аеиоуыьюя])$')
_BLANKS = str.maketrans({' ':None, '\u00a0':None, '\u202f':None, ',':'.', '−':'-'})
_PUN = frozenset(',:!—?')
_DROP = frozenset(('а без бы был была было были быть будет будут есть же за и как к ко на над об обо '
    'о по при со с в во к из из-за у от до для под над между чем не ни к через то это этот эта эти тот та те '
    'являлся являлась являются является составлял составляла составило составляет составляют составили '
    'равен равна равны равно равнялся равняется также лишь уже что именно затем сначала сперва сначала вновь '
    'согласно данным документа источника тексте текст источнике документе поэтому но однако да так после '
    'произошел произошла произошло произошли состоялся состоялась состоялось состоялись').split()) | _PUN
_NEUTRAL = re.compile(
    r'^\s*(?:нет (?:данных|сведений|информации)|(?:в (?:документе|тексте|источнике) )?не (?:указано|упоминается|известно)|'
    r'не знаю|невозможно (?:сказать|определить|ответить)|недостаточно (?:данных|информации)|'
    r'(?:данных|сведений|информации) нет|уточните|подскажите|пожалуйста)\b',re.I)

class _Unknown(Exception):
    pass

def _split(text, limit):
    out=[]
    p=0
    def push(i,j):
        while i<j and text[i].isspace():i+=1
        while i<j and text[j-1].isspace():j-=1
        if j==i:return
        if j-i>1536 or len(out)>=limit:raise _Unknown
        piece=text[i:j]
        if not _ENUM.fullmatch(piece):
            out.append((i,j,piece))
    for m in _END.finditer(text):
        z=m[0][0]
        if z=='.':
            pos=m.start()
            prev=text[max(p,pos-9):pos].lower().split()
            if prev and prev[-1] in _ABBR:
                nxt=m.end()
                while nxt<len(text) and text[nxt] in ' \t':nxt+=1
                if nxt==len(text) or not text[nxt].isupper():continue
            if pos-p<4 and prev and prev[-1].isdecimal():continue
            if pos>p and text[pos-1].isupper() and (pos-p==1 or text[pos-2].isspace()):continue
        push(p,m.start() if z in ',;\r\n' else m.end())
        p=m.end()
    push(p,len(text))
    return out

def _wordlist(s):
    raw=_TOK.findall(s)
    if len(raw)>192 or any(len(t)>96 for t in raw):raise _Unknown
    lo=[t.lower().replace('ё','е') for t in raw]
    return raw,lo

def _stem(w):
    if len(w)<4:return w
    if w.endswith('ей'):return w[:-1]
    m=_SUFFIX.search(w)
    return w[:m.start()] if m and m.start()>=3 else w

# Productive predicate families. A grammatical inverse has a distinct voice
# marker. It is never treated as simple negation of the original predicate.
_ROOTS={}
def _family(key, prefixes, sign=1, voice=1):
    for stem in prefixes.split():
        _ROOTS.setdefault(stem[:3],[]).append((stem,('@'+key,sign,voice)))
_family('change','увелич повыш повыс возрос возрас вырас вырос подорож поднима поднял возвыси растет растут рост')
_family('change','уменьш пониж пониз сниз сниж сократ сокращ упал падае падени спад подешев убыва опусти',-1)
_family('open','открыл открыт открыв откро открыти')
_family('open','закрыл закрыт закрыв закро закрыти',-1)
_family('switch','включ подключ активир')
_family('switch','выключ отключ деактивир',-1)
_family('warm','нагрел нагрев нагреет нагрет согрел')
_family('warm','охлаж охлад остыл остыв',-1)
_family('support','одобри одобрен утвержден утверд поддерж')
_family('support','отклони отклонен отверг',-1)
_family('proof','подтверд подтвержден доказа доказан')
_family('proof','опроверг опроверже',-1)
_family('decide','принял принят')
_family('decide','отмен отклонять',-1)
_family('start','начал начат начин запусти запущ')
_family('stop','кончи закончи окончи заверши завершен')
_family('transfer','переда отправ направи направл пересла пересыл выда выдан вручи вручен отдал отдат подарил подарен достави доставлен')
_family('transfer','получи получен',1,-1)
_family('buy','купил купле приобрет приобрел приобрела приобрели приобрест')
_family('buy','продал продает продан продат',1,-1)
_family('win','победи выигра одолел побежден')
_family('win','проигра уступи',1,-1)
_family('pay','уплат перечисл заплат выплат перевел перевела перевели переведен')
_family('sign','подписа подписыва')
_family('admit','назначи назначен')
_family('make','постро созда')
_family('say','заяви сообщи сообща сказа отметил добавил заявлен написа')
_family('arrive','прибыл прибыва прибуд приеха приехал приезжа')
_family('leave','выбыл уеха покину отправился')
_family('need','потребова требова')
_family('work','работа работал трудил трудит')
_family('prepare','подготов подготовлен')
_family('conduct','провел провела провели проведен проводи')
_family('produce','изготавли изготови изготовл произвел произвела произведен')
_family('repair','ремонтир отремонтир')
_family('set','разместил размещен располож находи')
_family('equip','оборуд оснащ')
_family('giveup','прекрати прекращен останови остановлен')
_PASS = re.compile(r'(?:[аеия]н|[еа]нн|[ыия]т)(?:а|о|ы)?$')
_ROLE=frozenset(('@transfer','@buy','@win','@pay','@support','@sign','@admit','@make','@produce',
                 '@decide','@say','@proof','@conduct','@prepare','@equip','@repair','@open'))
_BIDI=frozenset(('@transfer','@buy','@win','@pay'))
def _sense(w,cache):
    got=cache.get(w)
    if got is not None:return got
    for pref,result in _ROOTS.get(w[:3],()):
        if w.startswith(pref):
            if pref=='отправ' and w.endswith(('ся','сь')):continue
            if pref=='рост' and w not in ('рост','роста','росту','ростом','росте'):continue
            got=result
            break
    else:
        got=(_stem(w),1,0)
    cache[w]=got
    return got

def _put(dic,translation,*alternatives):
    for text in alternatives:
        seq=tuple(text.split())
        dic.setdefault(seq[0],[]).append((seq,translation))

def _match(table,t,i):
    for seq,x in table.get(t[i],()):
        n=len(seq)
        if tuple(t[i:i+n])==seq:return n,x
    return 0,None

_MOD={}
_put(_MOD,'optional','не обязаны','не обязан','не обязана','не обязано',
     'не нужно','не требуется','не обязательно','необязательно','необязательна','необязателен','необязательны')
_put(_MOD,'ban','не разрешается','не разрешено','не допускается','не допускаются','не должен','не должны','не должна','не вправе','запрещено',
     'запрещены','запрещен','запрещена','запрещается','запретили','недопустимо','недопустим','нельзя')
_put(_MOD,'permit','не запрещено','не запрещается','можно','разрешается','разрешены','разрешено','разрешен',
     'разрешена','допускается','допустимо','вправе','дозволено','позволено')
_put(_MOD,'must','обязательно','обязана','обязано','обязан','обязаны','обязательны','должны','должен',
     'должна','должно','необходимо','требуется','нужно','надлежит','следует','обязателен','обязательна')
_put(_MOD,'some','не каждый','не все','некоторые','некоторым','некоторых','часть','порой','иногда',
     'отдельные','частично','часто','многие')
_put(_MOD,'all','каждый','каждое','каждая','каждому','каждой','все','всегда','всем','любая','любой',
     'любое','любые','всех','полностью','обязательно всегда')
_put(_MOD,'possible','не исключено','может','могут','мог','могли','могла','возможно','возможен','возможна',
     'возможны','возможность','вероятно','предположительно','предполагается','по оценке','по прогнозу')
_put(_MOD,'plan','собирается','планирует','планируют','планируется','намерены','намерена','намерен',
     'намечено','запланировано','запланирована','намечена','ожидается','предстоит')
_put(_MOD,'later','будут','будет','предстоит','буду','будем')
_put(_MOD,'exclusive','только','лишь','исключительно','единственный','единственная')
_put(_MOD,'assert','независимо','безусловно','несомненно','наверняка','точно','в любом случае','без условий')
_put(_MOD,'both','не только')
_GUARD={}
_put(_GUARD,'only_if','только при условии','только при наличии','только если','только при','лишь если',
     'лишь при наличии','лишь при','исключительно при','только после')
_put(_GUARD,'if','если','при условии что','при условии','при наличии','при получении','при выполнении',
     'в случае если','в случае','при соблюдении','при достижении','при предъявлении','при подаче')
_put(_GUARD,'absent','при отсутствии','в отсутствие','при нехватке')
_put(_GUARD,'except','за исключением','кроме случаев когда','кроме','исключая')
_ORDER={}
_put(_ORDER,('before',1),'до того как','прежде чем','перед тем как','раньше чем','до','перед',
     'ранее','раньше','предшествовал','предшествовала','предшествовало','предшествовали','предшествует')
_put(_ORDER,('before',-1),'после того как','после','позже чем','позднее чем','позже','позднее',
     'вслед за','следует за')
_put(_ORDER,('before',1),'затем','потом','впоследствии','после чего')
_put(_ORDER,('cause',1),'вызвал','вызвала','вызвало','вызвали','вызывает','привел к','привела к','привело к',
     'привели к','приводит к','влечет','повлек','повлекло','повлекла','породил','породило','породила',
     'спровоцировал','спровоцировало','спровоцировала','стала причиной','стал причиной','является причиной')
_put(_ORDER,('cause',-1),'потому что','так как','из-за','вследствие','по причине','благодаря','в результате',
     'вызван','вызвана','вызвано','вызваны','обусловлен','обусловлена','обусловлено','обусловлены',
     'объясняется','является следствием')
for _table in (_ORDER,_GUARD,_MOD):
    for _rows in _table.values():_rows.sort(key=lambda x:-len(x[0]))

# Exact decimal arithmetic on integers. Numbers are kept attached to the
# statement carrying them. No conversion between dimensions or currencies.
_UNITS={}
def _units(kind, scale, names):
    for x in names.split():_UNITS[x]=(kind,scale)
_units('length',1,'мм миллиметр миллиметра миллиметров миллиметрах')
_units('length',10,'см сантиметр сантиметра сантиметров сантиметрах')
_units('length',100,'дм дециметр дециметра дециметров')
_units('length',1000,'м метр метра метров метрах метрами')
_units('length',10**6,'км километр километра километров километрах')
_units('mass',1,'мг миллиграмм миллиграмма миллиграммов')
_units('mass',1000,'г гр грамм грамма граммов граммах')
_units('mass',10**6,'кг килограмм килограмма килограммов килограммах')
_units('mass',10**9,'т тонна тонны тонн тоннах')
_units('volume',1,'мл миллилитр миллилитра миллилитров')
_units('volume',1000,'л литр литра литров литрах')
_units('period',1,'сек секунда секунды секунд секундах')
_units('period',60,'мин минута минуты минут минутах')
_units('period',3600,'ч час часа часов часах')
_units('period',86400,'дн день дня дней суток сутки сут')
_units('percent',1,'% процент процента процентов')
_units('ruble',1,'коп копейка копейки копеек')
_units('ruble',100,'руб рубль рубля рублей рублях ₽')
_units('dollar',1,'доллар доллара долларов')
_units('euro',1,'евро')
_units('year',1,'год года году лет годах гг')
_units('pieces',1,'шт штука штуки штук')
_MULT={x:10**power for power,group in (
    (3,'тыс тысяч тысяча тысячи тысячами'), (6,'млн миллион миллиона миллионов'),
    (9,'млрд миллиард миллиарда миллиардов')) for x in group.split()}
_MONTH={x:j for j,g in enumerate(('январь января январе янв','февраль февраля феврале фев февр',
    'март марта марте мар','апрель апреля апреле апр','май мая мае','июнь июня июне июн',
    'июль июля июле июл','август августа августе авг','сентябрь сентября сентябре сент сен',
    'октябрь октября октябре окт','ноябрь ноября ноябре ноя','декабрь декабря декабре дек'),1)
    for x in g.split()}
_CARD={x:j for j,g in enumerate(('ноль нуль нуля','один одна одно одного одной','два две двух двое',
    'три трех трое','четыре четырех четверо','пять пяти','шесть шести','семь семи','восемь восьми',
    'девять девяти','десять десяти','одиннадцать одиннадцати','двенадцать двенадцати',
    'тринадцать тринадцати','четырнадцать четырнадцати','пятнадцать пятнадцати','шестнадцать',
    'семнадцать','восемнадцать','девятнадцать')) for x in g.split()}
_CARD.update({x:j*10 for j,x in enumerate('двадцать тридцать сорок пятьдесят шестьдесят семьдесят восемьдесят девяносто'.split(),2)})
_CARD.update({x:j*100 for j,x in enumerate('сто двести триста четыреста пятьсот шестьсот семьсот восемьсот девятьсот'.split(),1)})
_BOUND={}
_put(_BOUND,'le','не более чем','не более','не больше','не выше','не превышает','максимум','как максимум',
     'не позднее','не позже','до','≤','< =')
_put(_BOUND,'ge','не менее чем','не менее','не меньше','не ниже','минимум','как минимум','по меньшей мере',
     'не раньше','не ранее','≥','> =')
_put(_BOUND,'lt','менее','меньше','ниже','раньше','ранее','<')
_put(_BOUND,'gt','более','больше','выше','свыше','превышает','позже','позднее','>')
_put(_BOUND,'about','примерно','около','приблизительно','порядка','ориентировочно')
_put(_BOUND,'exact','ровно','точно','строго','в точности','=')
_put(_BOUND,'from','от','с')

def _numeric(z):
    return z in _CARD or z[-1:].isdecimal()

def _amount(words,i):
    """Parse one amount, date or a scaled integer. Return end, dimension, value."""
    n=len(words)
    z=words[i]
    if z in _CARD:
        value=_CARD[z]
        i+=1
        while i<n and words[i] in _CARD and value%10==0 and value>=20:
            u=_CARD[words[i]]
            if not 0<u<(100 if value%100==0 else 10):break
            value+=u
            i+=1
        value*=_SCALE
    else:
        i+=1
        clean=z.translate(_BLANKS)
        if clean.isdecimal():
            if len(clean)>24:raise _Unknown
            value=int(clean)*_SCALE
        else:
            m=_DIGITDATE.fullmatch(clean)
            if m:
                a,b,c=m.groups()
                if len(a)==4:a,c=c,a
                day,month,year=int(a),int(b),int(c)
                if not 1<=month<=12 or not 1<=day<=31:raise _Unknown
                if i<n and words[i] in ('г','года','году'):i+=1
                return i,'date',year*10000+month*100+day
            integer,_,frac=clean.lstrip('+-').partition('.')
            if len(integer)>24 or len(frac)>9 or not (integer+frac).isdecimal():raise _Unknown
            value=int(integer+frac.ljust(9,'0'))
            if clean[0]=='-':value=-value
    if i<n and words[i] in _MONTH and _SCALE<=value<=31*_SCALE and not value%_SCALE:
        day=value//_SCALE
        month=_MONTH[words[i]]
        i+=1
        year=0
        if i<n and len(words[i])==4 and words[i].isdecimal():
            year=int(words[i])
            i+=1
            if i<n and words[i] in ('г','года','году'):i+=1
        return i,'date',year*10000+month*100+day
    if i<n and words[i] in _MULT:
        value*=_MULT[words[i]]
        i+=1
    if i<n and words[i] in _UNITS:
        if words[i]=='г' and 1000*_SCALE<=value<10000*_SCALE:
            return i+1,'year',value
        dim,scale=_UNITS[words[i]]
        return i+1,dim,value*scale
    return i,'',value

def _quantity(lo,i):
    marker,how=_match(_BOUND,lo,i)
    n=len(lo)
    j=i+marker
    if j>=n or not _numeric(lo[j]):return None
    j,dim,v=_amount(lo,j)
    if how=='from':
        if j+1<n and lo[j] in ('до','по') and _numeric(lo[j+1]):
            k,unit,w=_amount(lo,j+1)
            if dim and unit and dim!=unit:raise _Unknown
            if not dim and unit:
                if unit=='date':raise _Unknown
                mult=_UNITS.get(lo[k-1],(unit,1))[1]
                v*=mult
                if k>=2 and lo[k-2] in _MULT:v*=_MULT[lo[k-2]]
            if v>w:raise _Unknown
            return k,(dim or unit,v,w,True,True,False)
        if lo[i]=='с':return None
        how='ge'
    if how in ('le','lt'):interval=(dim,None,v,False,how=='le',False)
    elif how in ('ge','gt'):interval=(dim,v,None,how=='ge',False,False)
    else:interval=(dim,v,v,True,True,how=='about')
    return j,interval

def _entails(source,claim):
    """A narrower source interval licenses a weaker claim, never the reverse."""
    if source==claim:return True
    dim,l,h,lc,hc,approx=source
    other,x,y,xc,yc,near=claim
    if dim!=other:return False if dim and other else None
    if near:
        return True if l==h==x==y else None
    if approx:return False if x==y else None
    if x is not None and (l is None or l<x or (l==x and lc and not xc)):return False
    if y is not None and (h is None or h>y or (h==y and hc and not yc)):return False
    return True

def _attachments(values,items,lo):
    if not values:return ()
    if len(values)==1:return (('',values[0][1]),)
    out=[]
    for pos,v in values:
        nearest=[]
        for j,k in items:
            if k.startswith('@') or ',' in lo[min(pos,j):max(pos,j)]:continue
            nearest.append((abs(pos-j),j,k))
        if nearest:
            key=min(nearest)[2]
        else:key=''
        out.append((key,v))
    return tuple(out)

def _numeric_relation(left,right):
    if len(left)!=len(right):return None
    if left==right:return True
    a={(key,v[0]):v for key,v in left}
    b={(key,v[0]):v for key,v in right}
    if len(a)==len(b)==len(left) and a.keys()==b.keys():
        relations=[_entails(b[k],v) for k,v in a.items()]
    elif len(left)==1:relations=[_entails(right[0][1],left[0][1])]
    else:return None
    if False in relations:return False
    return None if None in relations else True


def _protect(lo):
    """Index the antecedent separately. A shared subject alone is not proof."""
    found=[]
    j=0
    while j<len(lo):
        size,name=_match(_GUARD,lo,j)
        if not size:
            j+=1
            continue
        end=j+size
        if end<len(lo) and lo[end]==',':end+=1
        try:k=lo.index(',',end)
        except ValueError:k=len(lo)
        if j==0 and k==len(lo):raise _Unknown
        if end>=k:raise _Unknown
        found.append((j,end,k,name))
        j=k+1
    if not found:return None,lo
    if len(found)!=1:raise _Unknown
    i,j,k,name=found[0]
    return (name,lo[j:k]),lo[:i]+lo[k+1:]

def _oriented(lo):
    """Return main words without the connective and the two ordered operands."""
    n=len(lo)
    i=0
    found=None
    while i<n:
        size,edge=_match(_ORDER,lo,i)
        if not size:
            i+=1
            continue
        j=i+size
        if edge[0]=='before' and ((j<n and _numeric(lo[j])) or (i and lo[i-1]=='не')):
            i=j
            continue
        if found is not None:raise _Unknown
        if i==0:
            try:k=lo.index(',',j)
            except ValueError:raise _Unknown
            a,b=lo[j:k],lo[k+1:]
            direction=-edge[1]
        else:
            a,b=lo[:i],lo[j:]
            direction=edge[1]
        if not a or not b:raise _Unknown
        found=(edge[0],a,b) if direction==1 else (edge[0],b,a)
        i=j
    return found

def _sig(lo,cache):
    parts=[]
    for word in lo:
        if word=='не':parts.append('!')
        elif word in _DROP:continue
        elif _numeric(word):parts.append('#'+word.translate(_BLANKS))
        else:
            key,sgn,_=_sense(word,cache)
            parts.append(('-' if sgn<0 else '')+key)
    return tuple(sorted(parts))

def _proper(raw,lo,j):
    if not raw[j][0].isupper() or len(raw[j])<2:return False
    if j or raw[j].isupper():return True
    return lo[j] not in _DROP and lo[j] not in _MOD

def _roles(items,names,verbs,lo):
    """Use directional prepositions, dative, and instrumental before word order."""
    known=[e for e in verbs if e[1] in _ROLE]
    if len(known)>1:return None
    if not known:
        if len(names)==2 and len(items)==3 and 0 in names and items[-1][0] in names:
            if lo[items[1][0]].endswith(('л','ла','ли','ло','ет','ит','ют','ут','ят','ат')):
                return tuple(key for i,key in items if i in names)
        return ()
    pivot,action,voice=known[0]
    passive=bool(_PASS.search(lo[pivot]))
    participants=[(i,k) for i,k in items if not k.startswith('@')]
    if not participants:return ()
    if len(participants)>5:return None
    if action not in _BIDI:
        if len(participants)==1:return ()
        if passive:
            ins=[k for i,k in participants if lo[i].endswith(('ом','ем','ым','им','ою','ой','ей','ами','ями'))]
            if len(ins)==1:return (ins[0],)
            return None
        actor=[k for i,k in participants if i<pivot and (i==0 or lo[i-1] not in ('у','к','с','на','в','для','из','по'))]
        post=[k for i,k in participants if i>pivot and i in names and lo[i-1] not in ('в','по','к','для','от','у','с','на')
              and not lo[i].endswith(('у','ю','е','ам','ям'))]
        if len(post)==1 and (len(names)==1 or len(participants)==2):return (post[0],)
        if len(actor)==1:return (actor[0],)
        return None
    if len(names)>=2:participants=[(i,k) for i,k in participants if i in names]
    if len(participants)==1:return None if voice<0 else ()
    if len(names)<2 and len(participants)>2:return None
    if len(participants)!=2:return None
    (a,x),(b,y)=participants
    if x==y:return None
    words=(lo[a],lo[b])
    pre=(lo[a-1] if a else '',lo[b-1] if b else '')
    if voice<0:
        for h,p in enumerate(pre):
            if p in ('у','от','из'):return (x,y) if h==0 else (y,x)
    for h,p in enumerate(pre):
        if p in ('для','к','ко'):return (y,x) if h==0 else (x,y)
    if passive:
        inst=[w.endswith(('ом','ем','ым','им','ою','ой','ей','ами','ями')) for w in words]
        if inst[0]!=inst[1]:agent=inst.index(True)
        else:return None
    else:
        dative=[w.endswith(('у','ю','е','ам','ям','ой','ему','ому')) for w in words]
        if dative[0]!=dative[1]:agent=dative.index(False)
        elif a<pivot<b:agent=0
        else:return None
    if voice<0:agent=1-agent
    return (x,y) if agent==0 else (y,x)

def _parse(row,cache):
    raw,lo=row
    if not lo or '?' in lo:return None
    protection,body=_protect(lo)
    if protection:
        typ,guard=protection
        guard=_sig(guard,cache)
        if not guard:return None
        guard=(typ,guard)
    else:guard=None
    rel=_oriented(body)
    if rel:
        relation=rel[0],_sig(rel[1],cache),_sig(rel[2],cache)
        if not relation[1] or not relation[2]:return None
        body=rel[1]+[',']+rel[2]
    else:relation=None
    # Retain the capitalisation of each token even when a condition moved.
    capitals={lo[i] for i in range(len(lo)) if _proper(raw,lo,i)}
    nums=[]
    items=[]
    verbs=[]
    neg=[]
    names=set()
    modes=set()
    switches=[]
    i=0
    n=len(body)
    invert=False
    while i<n:
        z=body[i]
        if z in _BOUND or _numeric(z):
            value=_quantity(body,i)
            if value is not None:
                nums.append((i,value[1]))
                i=value[0]
                continue
        size,mode=_match(_MOD,body,i)
        if size:
            if mode!='both':modes.add(mode)
            i+=size
            continue
        if z in ('не','ни','нет','никто','никогда','без') or z.startswith(('отсутству','отсутстви')):
            invert=True
            i+=1
            continue
        if z in _DROP:
            i+=1
            continue
        key,sign,voice=_sense(z,cache)
        if key.startswith('@'):
            verbs.append((i,key,voice))
            switches.append((key,sign))
        elif z in capitals:names.add(i)
        if invert:
            neg.append(key)
            invert=False
        items.append((i,key))
        i+=1
    if invert:
        if items:neg.append(items[-1][1])
        else:return None
    if not items:return None
    keys=tuple(k for _,k in items)
    who=tuple((j,k) for j,(i,k) in enumerate(items) if i in names)
    bound=_attachments(nums,items,body)
    actors=_roles(items,names,verbs,body) if not relation else ()
    return (tuple(sorted(keys)),keys,who,guard,relation,actors,tuple(sorted(neg)),
            tuple(sorted(switches)),frozenset(modes),bound)

def _modal(answer,doc):
    if answer==doc:return True
    if 'assert' in answer and not doc:
        return None
    if 'assert' in doc and not answer:return True
    if (answer-doc)&{'all','exclusive','must','ban','permit','optional','assert'}:return False
    if (doc-answer)&{'plan','later','possible','some','ban','must','optional','exclusive'}:return False
    return None

def _compare(a,d):
    """0 indicates corroboration, positive values describe conflicts."""
    if not a or not d:return None
    core,seq,names,guard,relation,roles,neg,sign,mode,amount=a
    ref,rseq,rnames,rguard,edge,rroles,rneg,rsign,rmode,rval=d
    conflict=0
    if core!=ref:
        if guard and rguard and guard[1]==ref and rguard[1]==core:
            return _SCOPE
        if len(core)!=len(ref) or len(core)<3:return None
        diff=[j for j in range(len(seq)) if seq[j]!=rseq[j]]
        if len(diff)!=1:return None
        i=diff[0]
        if (i,seq[i]) not in names or (i,rseq[i]) not in rnames:return None
        if len(set(core)&set(ref))<2 or seq[i] in ref or rseq[i] in core:return None
        if (guard,relation,neg,sign,mode,amount)!=(rguard,edge,rneg,rsign,rmode,rval):return None
        return _PERSON
    if guard!=rguard:
        if rguard and not guard:conflict|=_SCOPE
        elif guard and rguard and (guard[1]==rguard[1] or guard[0]==rguard[0]):conflict|=_SCOPE
        else:return None
    if relation!=edge:
        if (relation and edge and relation[0]==edge[0]
                and relation[1:]==edge[:0:-1] and relation[1]!=relation[2]):conflict|=_DIR
        else:return None
    if roles!=rroles:
        if roles and rroles and len(roles)==2 and roles==rroles[::-1]:conflict|=_DIR
        elif roles and rroles and len(roles)==len(rroles)==1:
            if len(core)==3 and any(k in _ROLE for k in core):conflict|=_DIR
            else:return None
        elif not (relation or sign==rsign and seq==rseq and not any(k in _BIDI for k in core)):return None
    if neg!=rneg or sign!=rsign:
        if neg!=rneg and sign!=rsign:return None
        conflict|=_NEG
    modal=_modal(mode,rmode)
    if modal is None:return None
    if not modal:conflict|=_SCOPE
    numeric=_numeric_relation(amount,rval)
    if numeric is None:return None
    if not numeric:conflict|=_Q
    if len(core)==1 and not (amount or sign or guard or rguard or neg or rneg or mode or rmode):
        return None
    if guard==rguard and relation is None and roles is None and rroles is None and seq!=rseq:
        return None
    if any(k in _BIDI for k in core) and (roles is None or rroles is None) and not conflict:return None
    if seq!=rseq and not relation and not roles and not conflict:
        if not (amount or sign or guard or neg or mode):
            if len(core)==3 and seq[1]==rseq[1] and seq==rseq[::-1]:return None
            if len(core)>3 and not set(names)&set(rnames):return None
    return conflict

def _terms(lo,cache):
    out=set()
    for z in lo:
        if z in _DROP or z in _MOD:continue
        if z[-1:].isdecimal():
            out.add('#'+z.translate(_BLANKS))
        else:out.add(_sense(z,cache)[0])
    return out

def _cropped(sentence,part):
    """Catch immediate negation dropped by selecting a proper substring."""
    part=part.strip()
    if len(part)>=len(sentence) or not part:return False
    p=sentence.find(part)
    if p<=0 or sentence.find(part,p+1)>=0 or sentence[p-1].isalnum():return False
    if sentence[p+len(part):].strip(' .!?»:,;-—\t'):return False
    tokens=sentence[:p].lower().split()
    return bool(tokens and tokens[-1] in ('не','никогда','нельзя') and not part.lower().startswith(('только ','менее ','более ','позже ','ранее ','все ')))

def _evaluate(doc,answer):
    if not doc or not answer or len(doc)>65536 or len(answer)>16384:return _MISS
    parts=_split(answer,64)
    clauses=_split(doc,384)
    if not parts or not clauses:return _MISS
    cache={}
    raw=[]
    parsed={}
    labels={}
    by={}
    for _,_,s in clauses:
        if s in labels:continue
        record=_wordlist(s)
        if '?' in record[1] or _NEUTRAL.match(s):continue
        j=len(raw)
        labels[s]=j
        raw.append((s,record))
        for key in _terms(record[1],cache):
            if key not in by:by[key]=[j]
            elif by[key] is not None:
                if len(by[key])>=32:by[key]=None
                else:by[key].append(j)
    if not raw:return _MISS
    positives=negatives=bits=0
    best=None
    for lo,hi,text in parts:
        row=_wordlist(text)
        if '?' in row[1] or _NEUTRAL.match(text):continue
        if text in labels:
            positives+=1
            continue
        a=_parse(row,cache)
        if a is None:continue
        choices=sorted((len(by[k]),k) for k in _terms(row[1],cache) if by.get(k))
        counts={}
        for _,term in choices[:7]:
            for candidate in by[term]:counts[candidate]=counts.get(candidate,0)+1
        ids=sorted(counts,key=lambda v:(-counts[v],v))
        ambiguous=len(ids)>7 and counts[ids[6]]==counts[ids[7]]
        found=None
        for pos in ids[:7]:
            statement,record=raw[pos]
            if pos not in parsed:
                try:parsed[pos]=_parse(record,cache)
                except _Unknown:parsed[pos]=None
            signal=_compare(a,parsed[pos])
            if signal is None and _cropped(statement,text):signal=_NEG
            if signal==0:
                found=0
                break
            if signal and (found is None or found==_PERSON):found=signal
        if found==0:positives+=1
        elif found and not ambiguous:
            negatives+=1
            bits|=found
            if best is None or hi-lo>best[1]-best[0]:best=(lo,hi)
    n=len(parts)
    info=((positives+negatives)/n,positives/n,negatives/n,
          *(float(bool(bits&flag)) for flag in (_Q,_DIR,_SCOPE,_NEG,_PERSON)))
    if best is not None:return ('add',best[0],best[1]),info
    return (_CLEAR if positives==n else _NO),info

def inspect_features64(doc: str, answer: str):
    """Return action, features. Unknown or oversized inputs abstain."""
    if not isinstance(doc,str) or not isinstance(answer,str):return _MISS
    try:return _evaluate(doc,answer)
    except _Unknown:return _MISS

def inspect64(doc: str, answer: str):
    """Half-open coordinates on the original answer. No model or corpus access."""
    return inspect_features64(doc,answer)[0]

def features64(doc: str, answer: str):
    """Three fractions followed by five binary, non-probabilistic signals."""
    return inspect_features64(doc,answer)[1]
