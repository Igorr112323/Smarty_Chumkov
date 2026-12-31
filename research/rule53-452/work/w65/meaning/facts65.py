"""Local fact differences for otherwise identical Russian statements."""
import re

_TOKEN = (r'\d{4}-\d\d-\d\d|\d{1,2}\.\d{1,2}\.\d{4}|\d{1,2}:\d\d|'
          r'[+−-]?(?:\d{1,3}(?:[ \xa0\u202f]\d{3})+|\d+)(?:[.,]\d+)?|'
          r'[^\W\d_]+(?:[-‑][^\W\d_]+)*|«[^«»]+»|"[^"]+"|°[CСсc]?|\S')
_MONTHS = 'января февраля марта апреля мая июня июля августа сентября октября ноября декабря'
_LOC = 'январе феврале марте апреле мае июне июле августе сентябре октябре ноябре декабре'
_SCOPE = ('всем','некоторым','все','некоторые','всех','некоторых')
_UNITS = (
    ('m',1,'мм'),('m',10,'см'),('m',1000,'м метр метра метров'),('m',1000000,'км километр километра километров'),
    ('deg',1,'°'),('c',1,'°с °c'),('g',1,'мг'),('g',1000,'г грамм грамма граммов'),('g',1000000,'кг килограмм килограмма килограммов'),
    ('l',1,'мл'),('l',1000,'л литр литра литров'),('r',1,'₽ руб рубль рубля рублей'),
    ('%',1,'% процент процента процентов'),('usd',1,'$ доллар доллара долларов'),('eur',1,'€ евро'),
    ('t',1,'сек секунда секунду секунды секунд'),('t',60,'мин минута минуту минуты минут'),
    ('t',3600,'ч час часа часов'),('t',86400,'сутки суток день дней дня'))
_PAIRS = ('разрешён запрещён|разрешен запрещен|разрешено запрещено|можно нельзя|'
          'открыт закрыт|открыта закрыта|открыто закрыто|открыты закрыты|'
          'включён отключён|включен отключен|включено отключено|одобрен отклонен|одобрено отклонено|'
          'доступна недоступна|доступен недоступен|доступно недоступно|есть нет|'
          'разрешается запрещается|вырос снизился|выросла снизилась')
_BOUNDS = {'менее':'<','меньше':'<','ниже':'<','больше':'>','более':'>','выше':'>','свыше':'>',
           'минимум':'>=','максимум':'<=','до':'до','после':'после','ровно':'=',
           'раньше':'раньше','позже':'позже','ранее':'раньше','позднее':'позже'}
_UNCLEAR = r'\b(?:от\s+[+−-]?\d|не\s+не|лишь бы|вероятно|вряд ли|или|либо|возможно|наверное|около|примерно|если бы|ли|может|приблизительно|якобы|вроде|будто|не только)\b'


def evidence(answer, document):
    """None means defer, () means supported, else original inclusive positions."""
    if not isinstance(answer,str) or not isinstance(document,str): return None
    if not 0 < len(answer) <= 2500 or not 0 < len(document) <= 24000: return None
    months, loc = _MONTHS.split(), _LOC.split()
    units = {w:(g,n) for g,n,ws in _UNITS for w in ws.split()}
    opp = {w:'!'+p for p in _PAIRS.split('|') for w in p.split()}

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
            if raw == 'не' or raw in ('только','исключительно') or raw in _BOUNDS:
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
                elif raw in ('только','исключительно'):
                    mod, edge = 'only', end
                    i += 1
                elif re.match(r'[+−-]?\d',items[i+1][0]):
                    mod, edge = _BOUNDS[raw], end
                    i += 1
                if i == len(items): raise ValueError
                raw, left, end = items[i]
            i += 1
            nxt = items[i][0] if i<len(items) else ''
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
                    if nxt in ('–','—','-','+','/','до') or re.match(r'[+−-]?\d',nxt): raise ValueError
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

    try:
        requested = list(statements(answer))
        if not requested: return None
        target = {k for k,_ in requested}
        chosen = {}
        for key, row in statements(document):
            if key not in target: continue
            if facts(chosen.setdefault(key,row)) != facts(row): return None
        if target != chosen.keys(): return None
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
                    if role.startswith('w') and x not in ('для','под','над','или','при','если','это','уже','как','что','все'):
                        anchor |= bool(re.search('[а-яё]{3}',x))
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
                    if x[0]==y[0] and aux[2]==u[2]: r = aux[3]
                    elif aux[:2]==u[:2]: l = aux[4]
                elif role in ('date','month','month_loc','day','time','year'): label = 'temporal'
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
    except ValueError:
        return None
