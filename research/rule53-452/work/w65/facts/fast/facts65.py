"""Local fact differences for otherwise identical Russian statements."""
import re

_TOKEN = (r'\d{4}-\d\d-\d\d|\d{1,2}\.\d{1,2}\.\d{4}|\d{1,2}:\d\d|'
          r'[+−-]?(?:\d{1,3}(?:[ \xa0\u202f]\d{3})+|\d+)(?:[.,]\d+)?|'
          r'[^\W\d_]+(?:[-‑][^\W\d_]+)*|«[^«»]+»|"[^"]+"|°[CСсc]?|\S')
_MONTHS = 'января февраля марта апреля мая июня июля августа сентября октября ноября декабря'
_LOC = 'январе феврале марте апреле мае июне июле августе сентябре октябре ноябре декабре'
_SCOPE = ('всем','некоторым','все','некоторые','всех','некоторых')
_UNITS = (
    ('m',1,'мм миллиметр миллиметра миллиметров миллиметру миллиметре миллиметром миллиметры миллиметрам миллиметрами миллиметрах'),
    ('m',10,'см сантиметр сантиметра сантиметров сантиметру сантиметре сантиметром сантиметры сантиметрам сантиметрами сантиметрах'),
    ('m',100,'дм дециметр дециметра дециметров дециметру дециметре дециметром дециметры дециметрам дециметрами дециметрах'),
    ('m',1000,'м метр метра метров метру метре метром метры метрам метрами метрах'),
    ('m',1000000,'км километр километра километров километру километре километром километры километрам километрами километрах'),
    ('deg',1,'° градус градуса градусов градусу градусе градусом градусы градусам градусами градусах'),
    ('c',1,'°с °c'),
    ('g',1,'мг миллиграмм миллиграмма миллиграммов миллиграмму миллиграмме миллиграммом миллиграммы миллиграммам миллиграммами миллиграммах'),
    ('g',1000,'г грамм грамма граммов грамму грамме граммом граммы граммам граммами граммах'),
    ('g',1000000,'кг килограмм килограмма килограммов килограмму килограмме килограммом килограммы килограммам килограммами килограммах'),
    ('g',1000000000,'т тонна тонны тонне тонну тонной тоннам тоннами тоннах тонн'),
    ('l',1,'мл миллилитр миллилитра миллилитров миллилитру миллилитре миллилитром миллилитры миллилитрам миллилитрами миллилитрах'),
    ('l',1000,'л литр литра литров литру литре литром литры литрам литрами литрах'),
    ('r',1,'₽ руб рубль рубля рублей рублю рубле рублем рублём рубли рублям рублями рублях'),
    ('%',1,'% процент процента процентов проценту проценте процентом проценты процентам процентами процентах'),
    ('usd',1,'$ доллар доллара долларов доллару долларе долларом доллары долларам долларами долларах'),
    ('eur',1,'€ евро'),
    ('t',1,'сек секунда секунды секунде секунду секундой секундам секундами секундах секунд'),
    ('t',60,'мин минута минуты минуте минуту минутой минутам минутами минутах минут'),
    ('t',3600,'ч час часа часов часу часе часом часы часам часами часах'),
    ('t',86400,'сутки суток суткам сутками сутках день дней дня дню днём днем дне дни дням днями днях'),
    ('t',604800,'неделя недели недель неделю неделе неделей неделям неделями неделях'))
_DAYS = ('понедельник понедельника понедельнику понедельником понедельнике понедельникам',
         'вторник вторника вторнику вторником вторнике вторникам',
         'среда среды среду среде средой средам','четверг четверга четвергу четвергом четверге четвергам',
         'пятница пятницы пятницу пятнице пятницей пятницам',
         'суббота субботы субботу субботе субботой субботам',
         'воскресенье воскресенья воскресенью воскресеньем воскресеньям')
_CARD = ('ноль нуль ноля нуля нолю нулю нолем нулем ноле нуле',
         'один одна одно одну одной одного одному одном одним одною','два две двух двум двумя',
         'три трех трем тремя','четыре четырех четырем четырьмя',
         'пять пяти пятью','шесть шести шестью','семь семи семью','восемь восьми восьмью восемью',
         'девять девяти девятью','десять десяти десятью','одиннадцать одиннадцати одиннадцатью',
         'двенадцать двенадцати двенадцатью','тринадцать тринадцати тринадцатью',
         'четырнадцать четырнадцати четырнадцатью','пятнадцать пятнадцати пятнадцатью',
         'шестнадцать шестнадцати шестнадцатью','семнадцать семнадцати семнадцатью',
         'восемнадцать восемнадцати восемнадцатью','девятнадцать девятнадцати девятнадцатью',
         'двадцать двадцати двадцатью','тридцать тридцати тридцатью','сорок сорока',
         'пятьдесят пятидесяти пятьюдесятью','шестьдесят шестидесяти шестьюдесятью',
         'семьдесят семидесяти семьюдесятью','восемьдесят восьмидесяти восьмьюдесятью восемьюдесятью',
         'девяносто девяноста')
_PAIRS = ('разрешён запрещён|разрешен запрещен|разрешено запрещено|можно нельзя|'
          'открыт закрыт|открыта закрыта|открыто закрыто|открыты закрыты|'
          'включён отключён|включен отключен|включено отключено|одобрен отклонен|одобрено отклонено|'
          'доступна недоступна|доступен недоступен|доступно недоступно|есть нет|'
          'разрешается запрещается|вырос снизился|выросла снизилась')
_BOUNDS = {'менее':'<','меньше':'<','ниже':'<','больше':'>','более':'>','выше':'>','свыше':'>',
           'минимум':'>=','максимум':'<=','до':'до','после':'после','ровно':'=',
           'раньше':'раньше','позже':'позже','ранее':'раньше','позднее':'позже'}
_UNCLEAR = r'\b(?:от\s+[+−-]?\d|не\s+не|лишь бы|не лишь|сто|двести|триста|четыреста|[а-я]+сот|тысяч[а-я]*|миллион[а-я]*|миллиард[а-я]*|вероятно|вряд ли|или|либо|возможно|наверное|около|примерно|если бы|ли|может|приблизительно|якобы|вроде|будто|не только)\b'


def evidence(answer, document):
    """None means defer, () means supported, else original inclusive positions."""
    return prepare(document)(answer)


def conflict(answer,document):
    """Two comparable, different source values in the same matching context."""
    return prepare(document)(answer,True)


def prepare(document):
    """Return a single-request probe(answer, check=False), with no cross-request cache."""
    if not isinstance(document,str) or not 0<len(document)<=24000:
        return lambda answer,check=False: False if check else None
    months, loc = _MONTHS.split(), _LOC.split()
    units = {w:(g,n) for g,n,ws in _UNITS for w in ws.split()}
    opp = {w:'!'+p for p in _PAIRS.split('|') for w in p.split()}

    days = {w:i for i,s in enumerate(_DAYS) for w in s.split()}
    card = {w:(i if i<20 else 10*(i-18)) for i,s in enumerate(_CARD) for w in s.split()}

    def date(y,m,d):
        leap = y%4==0 and (y%100!=0 or y%400==0)
        if not 1<=m<=12 or not 1<=d<=(31,28+leap,31,30,31,30,31,31,30,31,30,31)[m-1]:
            raise ValueError
        return y,m,d

    def sentence(text, base, stop):
        if re.search(_UNCLEAR,text[base:stop],re.I): raise ValueError
        items = [(t[0].casefold(),t.start(),t.end()) for t in re.compile(_TOKEN).finditer(text,base,stop)]
        cells = []
        i = 0
        while i < len(items):
            raw, left, end = items[i]
            mod = ''
            start = left
            edge = left
            if raw == 'не' or raw in ('только','лишь','исключительно') or raw in _BOUNDS:
                if i+1 == len(items): raise ValueError
                if raw == 'не':
                    i += 1
                    word,_,edge = items[i]
                    if word in _BOUNDS:
                        mod = {'<':'>=','>':'<=','раньше':'не раньше','позже':'не позже'}.get(_BOUNDS[word])
                        if not mod: raise ValueError
                        i += 1
                    else:
                        if word not in opp and not re.search(r'(?:[еёюи]т|ут|ат|ят|[аеёиуыя]л|ла|ли|ло|лся|лась|лись|ан|ана|ано|ны|ется|ются)$',word):
                            raise ValueError
                        mod, edge = '!', end
                elif raw in ('только','лишь','исключительно'):
                    mod, edge = 'only', end
                    i += 1
                elif re.match(r'[+−-]?\d',items[i+1][0]) or items[i+1][0].replace('ё','е') in card:
                    mod, edge = _BOUNDS[raw], end
                    i += 1
                if i == len(items): raise ValueError
                raw, left, end = items[i]
            i += 1
            nxt = items[i][0] if i<len(items) else ''
            word = raw.replace('ё','е')
            if word in card:
                if cells and text[left].isupper() and not text[left:end].isupper(): raise ValueError
                if cells and cells[-1][1]=='от': raise ValueError
                v = card[word]
                rest = nxt.replace('ё','е')
                if rest in card:
                    u = card[rest]
                    if not 20<=v<90 or not 0<u<10: raise ValueError
                    straight = word in ('двадцать','тридцать','сорок','пятьдесят','шестьдесят','семьдесят','восемьдесят')
                    if straight != (rest in ('один','одна','одно','одну','два','две','три','четыре','пять','шесть','семь','восемь','девять')): raise ValueError
                    if not straight and word!='сорока' and rest!='одной' and word.endswith('ю')!=rest.endswith(('ю','мя','ним')): raise ValueError
                    v += u
                    end = items[i][2]
                    i += 1
                    nxt = items[i][0] if i<len(items) else ''
                if word in ('семью','сорока') and v in (7,40) and nxt not in units and not (cells and cells[-1][1] in ('число','значение','количество','величина','численность','результат')): raise ValueError
                raw = str(v)
            if nxt in days and raw in ('во','со'): raw=raw[0]
            role, value, aux = 'w'+raw, raw, None
            if raw[0].isdigit() or raw[0] in '+−-':
                if len(raw)>27 or (left>base and text[left-1].isalnum()): raise ValueError
                if raw.count('-')==2 or raw.count('.')==2:
                    parts = list(map(int,re.findall(r'\d+',raw)))
                    if '.' in raw: parts.reverse()
                    if not parts[0]: raise ValueError
                    role,value = 'date',date(*parts)
                elif ':' in raw:
                    h,m = map(int,raw.split(':'))
                    if h>23 or m>59: raise ValueError
                    role,value = 'time',(h,m)
                elif nxt in months and raw.isdigit() and len(raw)<=2:
                    month = months.index(nxt)+1
                    end = items[i][2]
                    i += 1
                    year = 0
                    if i<len(items) and re.fullmatch(r'\d{4}',items[i][0]):
                        year = int(items[i][0])
                        if not year: raise ValueError
                        end = items[i][2]
                        i += 1
                    role,value = ('date' if year else 'day'),date(year,month,int(raw))
                elif len(raw)==4 and raw.isdigit() and raw[0] in '12' and (
                     nxt in ('год','году','года') or nxt=='г' and (mod or i>1 and items[i-2][0] in ('в','к','с','на','по'))):
                    role,value='year',int(raw)
                else:
                    clean = ''.join(raw.split()).replace('−','-').replace(',','.')
                    digits,_,tail = clean.partition('.')
                    if len(digits.lstrip('+-'))>1 and digits.lstrip('+-').startswith('0'): raise ValueError
                    if nxt in ('–','—','-','+','/','до') or re.match(r'[+−-]?\d',nxt) or nxt.replace('ё','е') in card: raise ValueError
                    scale = 1
                    group = ''
                    finish = end
                    unit = end
                    if nxt in units:
                        group,scale = units[nxt]
                        _,unit,end = items[i]
                        i += 1
                    v,e = int(digits+tail),len(tail)
                    while e and v%10==0: v //= 10; e -= 1
                    aux = (v,e,scale,finish,unit)
                    v *= scale
                    while e and v%10==0: v //= 10; e -= 1
                    role,value = 'number',(group,v,e)
                if role in ('date','year') and i<len(items) and items[i][0] in ('г','год','года','году'):
                    i += 1
            elif raw[0] in '«"':
                value,role = ' '.join(raw[1:-1].split()),'quoted'
                left += 1
                end -= 1
                if not value: raise ValueError
            elif raw in opp:
                role = opp[raw]
            elif raw in months and text[left].islower():
                role = 'month'
            elif raw in loc and i>1 and items[i-2][0] in ('в','на','о','об'):
                role = 'month_loc'
            elif raw in days and cells and cells[-1][1] in ('в','на','к','по','перед','за','с','после','до','от','для'):
                role,value = ('weekly' if raw.endswith(('ам','ям')) else 'weekday'),days[raw]
            elif raw in _SCOPE:
                role = 'scope'+str(_SCOPE.index(raw)//2)
            elif raw.isalpha() or '‑' in raw or '-' in raw:
                cap = text[left].isupper()
                if cap and len(raw)>1 and raw not in ('вчера','потом','сегодня','завтра','затем','если','после') and (cells or text[left:end].isupper() or
                   (i<len(items) and text[items[i][1]].isupper())):
                    role = 'name'
            elif raw in ('—','–',':',',','(',')','#','*','•','№'):
                if mod: raise ValueError
                role = 'p'+raw
            elif ord(raw[0])>65535 and not cells:
                continue
            else:
                raise ValueError
            cells.append((role,value,mod,left,end,start,edge,aux))
        return cells

    def statements(text):
        start = 0
        for mark in re.finditer(r'(?<!\d)\.+|\.(?!\d)|[!?;\r\n]+|$',text):
            if '?' in mark[0]: raise ValueError
            if text[start:mark.start()].strip():
                row = sentence(text,start,mark.start())
                if not row: raise ValueError
                yield tuple(a[0] for a in row),row
            start = mark.end()

    def facts(row):
        return tuple((a[1],a[2]) for a in row)

    def collision(want,available):
        if len(available)<2:return False
        exact = False
        seen = {}
        for other in available:
            changed = [i for i,(a,b) in enumerate(zip(want,other)) if a[1:3]!=b[1:3]]
            if not changed:
                exact = True
                continue
            if len(changed)!=1 or len(want)<3:continue
            n = changed[0]
            a,b = want[n],other[n]
            role,x,p = a[:3]
            y,q = b[1:3]
            if p or q:
                if x!=y or {p,q}!={'','!'}:continue
                y=q
            elif role=='number':
                if x[0]!=y[0]:continue
            elif role=='name':
                y = y.rstrip('аеёиоуыэюяйь')
                if not y or x.rstrip('аеёиоуыэюяйь')==y:continue
            elif role not in ('date','month','month_loc','year','time','day','weekday','weekly','quoted') and not role.startswith('!'):
                continue
            stable = [c for i,c in enumerate(want) if i!=n and not c[0].startswith('p')]
            if len(stable)<2 or not any(anchor_word(c) for c in stable):continue
            if n in seen and seen[n]!=y:return True
            seen[n]=y
        return exact and bool(seen)

    def anchor_word(cell):
        return cell[0].startswith('w') and cell[1] not in ('для','под','над','или','при','если','это','уже','как','что','все') and isinstance(cell[1],str) and re.search('[а-яё]{3}',cell[1]) is not None

    index = last = None

    def run(answer,check):
        nonlocal index,last
        if not isinstance(answer,str) or not 0<len(answer)<=2500:return None
        if last is None or answer!=last[0]:
            try:
                parsed = tuple(statements(answer))
            except ValueError:
                parsed = ()
            last = answer,parsed
        requested = last[1]
        if not requested:return None
        if index is None:
            groups,counts = {},{}
            try:
                for key,row in statements(document):
                    counts[key] = counts.get(key,0)+1
                    groups.setdefault(key,{}).setdefault(facts(row),row)
            except ValueError:
                groups,counts = {},{}
            index = groups,counts
        groups,counts = index
        if check:
            if sum(counts.get(k,0) for k,_ in requested)>4096:return False
            return any(collision(row,groups[k].values()) for k,row in requested if k in groups)
        chosen = {}
        for key,_ in requested:
            variants = groups.get(key)
            if not variants or len(variants)!=1:return None
            chosen[key] = next(iter(variants.values()))
        output = []
        for key, row in requested:
            stable = edited = 0
            anchor = False
            prev = ''
            for a,b in zip(row,chosen[key]):
                role,x,mod,l,r,start,edge,aux = a
                y,other = b[1:3]
                joined,prev = prev,''
                if role.startswith('p'): continue
                if x==y and mod==other:
                    stable += 1
                    anchor |= anchor_word(a)
                    continue
                if mod != other:
                    if x != y or other=='only' or mod and other and ('!' in (mod,other) or 'only' in (mod,other)): return None
                    if '!' in (mod,other):
                        label = 'contradiction'
                        if mod: l = start
                    else:
                        label = 'scope'
                        if mod: l,r = start,edge
                elif mod=='!': return None
                elif role=='number':
                    label = 'number'
                    u = b[-1]
                    if bool(x[0]) != bool(y[0]): return None
                    if x[0]==y[0] and aux[2]==u[2]:
                        r = aux[3]
                        # A shared explicit unit remains a stable word in an anchored sequence.
                        if x[0] and len(row)==2 and any(
                            k!=key and sum(anchor_word(z) and z[1:3]==p[1:3]
                                           for z,p in zip(q,chosen[k]))>=2 for k,q in requested):
                            stable += 1
                    elif aux[:2]==u[:2]: l = aux[4]
                elif role in ('date','month','month_loc','day','time','year','weekday','weekly'): label = 'temporal'
                elif role in ('name','quoted'):
                    label = 'entity'
                    if role=='name':
                        if x.rstrip('аеёиоуыэюяйь') == y.rstrip('аеёиоуыэюяйь'): return None
                        if joined=='name':
                            l = output.pop()[0]
                        prev = 'name'
                elif role.startswith('!'): label = 'contradiction'
                elif role.startswith('scope'): label = 'scope'
                else: return None
                edited += 1
                output.append((l,r-1,label))
            if not anchor or stable<2 or stable<edited: return None
        return tuple(output)

    def probe(answer,check=False):
        try:
            value = run(answer,check)
        except ValueError:
            value = None
        return (value is True) if check else value
    return probe
