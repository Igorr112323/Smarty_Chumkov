"""Resolve unambiguous changes to attributed values. Return None on incomplete evidence."""
import re,math
class bank:
    _CARD=('ноль нуль ноля нуля нолю нулю нолем нулем ноле нуле', 'один одна одно одну одной одного одному одном одним одною', 'два две двух двум двумя', 'три трех трем тремя', 'четыре четырех четырем четырьмя', 'пять пяти пятью', 'шесть шести шестью', 'семь семи семью', 'восемь восьми восьмью восемью', 'девять девяти девятью', 'десять десяти десятью', 'одиннадцать одиннадцати одиннадцатью', 'двенадцать двенадцати двенадцатью', 'тринадцать тринадцати тринадцатью', 'четырнадцать четырнадцати четырнадцатью', 'пятнадцать пятнадцати пятнадцатью', 'шестнадцать шестнадцати шестнадцатью', 'семнадцать семнадцати семнадцатью', 'восемнадцать восемнадцати восемнадцатью', 'девятнадцать девятнадцати девятнадцатью', 'двадцать двадцати двадцатью', 'тридцать тридцати тридцатью', 'сорок сорока', 'пятьдесят пятидесяти пятьюдесятью', 'шестьдесят шестидесяти шестьюдесятью', 'семьдесят семидесяти семьюдесятью', 'восемьдесят восьмидесяти восьмьюдесятью восемьюдесятью', 'девяносто девяноста')
    _DAYS=('понедельник понедельника понедельнику понедельником понедельнике понедельникам', 'вторник вторника вторнику вторником вторнике вторникам', 'среда среды среду среде средой средам', 'четверг четверга четвергу четвергом четверге четвергам', 'пятница пятницы пятницу пятнице пятницей пятницам', 'суббота субботы субботу субботе субботой субботам', 'воскресенье воскресенья воскресенью воскресеньем воскресеньям')
    _LOC='январе феврале марте апреле мае июне июле августе сентябре октябре ноябре декабре'
    _MONTHS='января февраля марта апреля мая июня июля августа сентября октября ноября декабря'
    _PAIRS='разрешён запрещён|разрешен запрещен|разрешено запрещено|можно нельзя|открыт закрыт|открыта закрыта|открыто закрыто|открыты закрыты|включён отключён|включен отключен|включено отключено|одобрен отклонен|одобрено отклонено|доступна недоступна|доступен недоступен|доступно недоступно|есть нет|разрешается запрещается|вырос снизился|выросла снизилась'
    _UNITS=(('m', 1, 'мм миллиметр миллиметра миллиметров миллиметру миллиметре миллиметром миллиметры миллиметрам миллиметрами миллиметрах'), ('m', 10, 'см сантиметр сантиметра сантиметров сантиметру сантиметре сантиметром сантиметры сантиметрам сантиметрами сантиметрах'), ('m', 100, 'дм дециметр дециметра дециметров дециметру дециметре дециметром дециметры дециметрам дециметрами дециметрах'), ('m', 1000, 'м метр метра метров метру метре метром метры метрам метрами метрах'), ('m', 1000000, 'км километр километра километров километру километре километром километры километрам километрами километрах'), ('deg', 1, '° градус градуса градусов градусу градусе градусом градусы градусам градусами градусах'), ('c', 1, '°с °c'), ('g', 1, 'мг миллиграмм миллиграмма миллиграммов миллиграмму миллиграмме миллиграммом миллиграммы миллиграммам миллиграммами миллиграммах'), ('g', 1000, 'г грамм грамма граммов грамму грамме граммом граммы граммам граммами граммах'), ('g', 1000000, 'кг килограмм килограмма килограммов килограмму килограмме килограммом килограммы килограммам килограммами килограммах'), ('g', 1000000000, 'т тонна тонны тонне тонну тонной тоннам тоннами тоннах тонн'), ('l', 1, 'мл миллилитр миллилитра миллилитров миллилитру миллилитре миллилитром миллилитры миллилитрам миллилитрами миллилитрах'), ('l', 1000, 'л литр литра литров литру литре литром литры литрам литрами литрах'), ('r', 1, '₽ руб рубль рубля рублей рублю рубле рублем рублём рубли рублям рублями рублях'), ('%', 1, '% процент процента процентов проценту проценте процентом проценты процентам процентами процентах'), ('usd', 1, '$ доллар доллара долларов доллару долларе долларом доллары долларам долларами долларах'), ('eur', 1, '€ евро'), ('t', 1, 'сек секунда секунды секунде секунду секундой секундам секундами секундах секунд'), ('t', 60, 'мин минута минуты минуте минуту минутой минутам минутами минутах минут'), ('t', 3600, 'ч час часа часов часу часе часом часы часам часами часах'), ('t', 86400, 'сутки суток суткам сутками сутках день дней дня дню днём днем дне дни дням днями днях'), ('t', 604800, 'неделя недели недель неделю неделе неделей неделям неделями неделях'))
def norm(t):return ' '.join(t.casefold().replace('ё','е').split())
UNIT={norm(w):(d,s)for d,s,words in bank._UNITS for w in words.split()}
for d,s,words in (
    ('power',1,'вт ватт ватта ваттами ваттах ваттов'),('power',1000,'квт киловатт киловатта киловаттов'),
    ('power',1000000,'мвт мегаватт мегаватта мегаваттов'),
    ('energy',1,'дж джоуль джоуля джоулей'),('energy',1000,'кдж килоджоуль килоджоуля килоджоулей'),
    ('ha',1,'га гектар гектара гектаров'),('pcs',1,'шт штука штук штуки'),
    ('k',1,'кельвин кельвина кельвинов'),('v',1,'в вольт вольта вольтами вольтов')):
    UNIT.update({w:(d,s)for w in words.split()if w!='в'})
SCALE={k:s for s,ws in ((10**3,'тыс тысяч тысяча тысячи тысячам'),(10**6,'млн миллион миллиона миллионов'),
    (10**9,'млрд миллиард миллиарда миллиардов'),(10**12,'трлн триллион триллиона триллионов')) for k in ws.split()}
NUM={w:i if i<20 else 10*(i-18) for i,g in enumerate(bank._CARD) for w in g.split()}
NUM.update({s:v for s,v in zip('сто двести триста четыреста пятьсот шестьсот семьсот восемьсот девятьсот'.split(),range(100,1000,100))})
MONTH={w:i+1 for i,w in enumerate(bank._MONTHS.split())}
TIME=set((bank._MONTHS+' '+bank._LOC+' январь февраль март апрель май июнь июль август сентябрь октябрь ноябрь декабрь вчера сегодня завтра утром днем вечером ночью '+' '.join(bank._DAYS)).split())
ANT=bank._PAIRS.split('|')+['одобрил отклонил','одобрила отклонила','одобрили отклонили','одобрена отклонена','принят отклонен','принята отклонена','принято отклонено','разрешены запрещены','разрешена запрещена','работает простаивает','включены отключены','начала прекратила','продлено отменено','увеличился уменьшился','увеличилась уменьшилась','увеличилось уменьшилось','согласен против','выиграл проиграл','одобряет отклоняет','поддержал отверг','выше ниже','растет падает','полезен вреден']
OPP={norm(w):norm(g) for g in ANT if len(g.split())==2 for w in g.split()}
CAP={'не менее':'>=','не меньше':'>=','не ниже':'>=','минимум':'>=','не более':'<=','не больше':'<=','не выше':'<=','максимум':'<=',
    'больше':'>','более':'>','меньше':'<','менее':'<','свыше':'>','ровно':'=','ранее':'раньше','позднее':'позже','до':'до','после':'после'}
CAP.update({w:'all'for w in 'все всех всем каждому каждый каждая каждое всегда'.split()})
CAP.update({w:'some'for w in 'некоторые некоторых некоторым иногда часть несколько'.split()})
LIMIT=set('только исключительно лишь'.split())
BLOCK=r'\b(?:возможно|наверное|около|примерно|почти|якобы|может быть|могли|могла|могло|по-видимому|едва ли|вероятно|предположительно|либо|или|не только|вряд ли|если бы|неизвестно|нет (?:подтверждения|сведений|данных)|(?:сведений|данных|информации).{0,40} нет|не (?:указано|сообщается|известно|подтверждено)|ли|не менее чем|без учета)\b'
TOKEN=r'\d{4}-\d\d-\d\d|\d{1,2}\.\d{1,2}\.\d{4}|\d{1,2}:\d\d|[+−-]?(?:\d{1,3}(?:[ \xa0\u202f]\d{3})+|\d+)(?:[.,]\d+)?|[^\W\d_]+(?:[-‑][^\W\d_]+)*|°[СсCc]?|[^\s.]'
FUNCTION=set('для при что после если это только так был была было были под над перед как или уже более его нее еще чем них при все или чем без этот этот том тут она ими ему тогда также том затем кроме этой был'.split())
def verbal(x):
    return x in ('есть','нет','должен','должна','должны','надо','нужно','был','были','было','будет','будут','стал','шли','шел','дал','взял','рос','снес','можно','нельзя')or x in OPP or bool(re.fullmatch(r'[а-я]{3,}(?:ал|ила|ало|или|ила|ала|или|ело|али|ла|ил|ел|ла|ил[оаи]|и[лт]|ан|ен|ата|ята|ят|ена|ены|ено|ано|ли|ела|ешь|ете|ет|ат|ют|ит|ут|шь|лась|лся|лись|лось|[уеияю]тся)',x))
def date(y,m,d):
    if y and not 1<=y<=9999:raise ValueError()
    if not 1<=m<=12:raise ValueError()
    year=y or 2000
    leap=not year%4 and (year%100!=0 or year%400==0)
    if not 1<=d<=(31,28+int(leap),31,30,31,30,31,31,30,31,30,31)[m-1]:raise ValueError()
    return (y,m,d)
def decimal(x):
    x=x.replace(' ','').replace('−','-').replace(',','.')
    if len(x)>28:raise ValueError()
    whole,sep,frac=x.partition('.')
    return int(whole+frac),10**len(frac)
def tokens(s,off):
    ms=list(re.finditer(TOKEN,s.rstrip('!;')))
    w=[norm(m[0])for m in ms]+['']*5
    cells=[];i=0
    while i<len(ms):
        start=i;x=w[i];kind='w';key=x;extra=()
        if re.fullmatch(r'\d{4}-\d\d-\d\d',x):
            key=date(*map(int,x.split('-')));kind='date'
        elif re.fullmatch(r'\d{1,2}\.\d{1,2}\.\d{4}',x):
            key=date(*map(int,x.split('.')[::-1]));kind='date'
        elif re.fullmatch(r'\d{1,2}:\d\d',x):
            key=tuple(map(int,x.split(':')));kind='clock'
            if key[0]>=24 or key[1]>=60:raise ValueError()
        elif x.isdigit()and len(x)<=2 and w[i+1] in MONTH:
            i+=1;mon=MONTH[w[i]];yr=0
            if w[i+1].isdigit()and len(w[i+1])==4:
                i+=1;yr=int(w[i]);i+=int(w[i+1]in('г','год','года'))
            kind='date';key=date(yr,mon,int(x))
        elif x in NUM or x in ('полтора','полторы')or x[0].isdigit()or x[0]in '+−-' and len(x)>1 and x[1].isdigit():
            if x in NUM:
                value=NUM[x];den=1
                if value>=100 and w[i+1]in NUM and 0<NUM[w[i+1]]<100:
                    i+=1;value+=NUM[w[i]]
                if 20<=NUM[w[i]]<=90 and w[i+1]in NUM and 1<=NUM[w[i+1]]<=9:
                    i+=1;value+=NUM[w[i]]
            elif x in ('полтора','полторы'):value,den=3,2
            else:value,den=decimal(x)
            plain=ms[i].end()-1+off;scale=SCALE.get(w[i+1],1)
            if scale>1:i+=1;value*=scale
            end=ms[i].end()-1+off
            year=len(x)==4 and x.isdigit()and (w[i+1].startswith('год')or
                (w[i+1]=='г'and start>0 and w[start-1]in ('в','с','до','за','по','после','от','к','на')))
            if w[i+1]in UNIT and not year:
                i+=1;dim,ratio=UNIT[w[i]];u=ms[i].start()+off
            else:dim='';ratio=1;u=end+1
            kind='num'
            if year:kind='year';i+=1
            g=math.gcd(value,den);value//=g;den//=g
            extra=(value,den,ratio,end,u,dim,scale,plain)
            integer=value*ratio
            g=math.gcd(integer,den);integer//=g;den//=g
            key=(integer,den,dim)
        elif x in TIME:kind='time'
        elif x+' '+w[i+1] in CAP:
            key=CAP[x+' '+w[i+1]];kind='scope';i+=1
        elif x in CAP:key=CAP[x];kind='scope'
        elif x in LIMIT:key='only';kind='only'
        elif x=='не' and verbal(w[i+1]):
            i+=1;kind='neg';key=w[i]
        elif x in OPP:kind='opp'
        elif x in ('«','»','"','“','”'):key='"'
        elif len(x)>1 and ms[i][0][0].isupper() and x.isalpha() and x not in FUNCTION:kind='name'
        cells.append((kind,key,off+ms[start].start(),off+ms[i].end()-1,extra))
        i+=1
    return cells
def pieces(t):
    rows=[];left=0
    for sep in re.finditer(r'[.!;]+(?=\s|$)|\n+|$',t):
        x=left;left=sep.end()
        s=t[x:left].strip()
        if not s:continue
        x=t.find(s,x,left)
        cells=tokens(s,x)
        if not cells:raise ValueError()
        rows.append((x,x+len(s)-1,s,cells))
    return rows

def shape(cell):
    k,v=cell[:2]
    if k=='w' or k=='name':return ('w',v)
    return (k,v)
def word(cell):
    return cell[0]in('w','name','opp')and len(cell[1])>=3 and cell[1] not in FUNCTION and cell[1].isalpha()
def classify(a,b):
    k,v,l,r,p=a;h,t,_,_,q=b
    if shape(a)==shape(b):return ()
    if k==h=='num':
        if v[2]!=t[2]:return
        if p[2]==q[2]:r=p[7]if p[6]==q[6]else p[3]
        elif p[:2]==q[:2]:l=p[4]
        return l,r,'number'
    if k==h and k in ('date','clock','time','year'):
        if k=='date' and bool(v[0])!=bool(t[0]):return
        return l,r,'temporal'
    if k==h=='scope':return l,r,'scope'
    if k==h=='name':
        if v.rstrip('аеёиоуыэюяйь')==t.rstrip('аеёиоуыэюяйь'):return
        return l,r,'entity'
    if k==h=='opp'and OPP[v]==OPP[t]or (k=='neg')!=(h=='neg')and v==t:
        return l,r,'contradiction'
def compare(left,right):
    if abs(len(left)-len(right))>1:return
    edit=[];good=0;anchors=0;past=0
    if len(left)!=len(right):
        if len(left)<len(right):return
        ks=[j for j,c in enumerate(left)if c[0]=='only']
        if len(ks)!=1:return
        j=ks[0]
        edit.append((*left[j][2:4],'scope'))
        left=left[:j]+left[j+1:]
    aligned=[]
    for i,(a,b)in enumerate(zip(left,right)):
        out=classify(a,b)
        if out==():
            anchors+=word(a)
            good+=word(a)or a[0]in ('num','time','date','neg','year','clock')
            continue
        if out is None:
            if a[0]==b[0]=='w'and verbal(a[1])and verbal(b[1])and a[1].rstrip('аои')==b[1].rstrip('аои'):
                past+=1;anchors+=1;good+=1;continue
            return
        if out[-1]=='entity':
            if aligned and aligned[-1]==i-1:out=(edit.pop()[0],out[1],out[2])
            aligned.append(i)
        edit.append(out)
    if past:
        if len(aligned)!=2 or past!=1:return
        strip=lambda x:x[1].rstrip('аеёиоуыэюяйь')
        j,k=aligned
        if not (strip(left[j])==strip(right[k])and strip(left[k])==strip(right[j])):return
    if not edit:return []
    if len(edit)>4 or not anchors:return
    if good<2:
        if len(edit)!=1:return
        t=edit[0][-1]
        quantified=t in ('number','temporal')and any(x[0]in('num','year','date','clock')for x in left)
        signed=t=='contradiction'and any(x[0]in ('neg','opp')for x in left+right)
        named=t=='entity'and any(c[1]=='"'for c in left)
        if not(quantified or signed or named):return
    return edit
def thin(text):return norm(text.strip(' \t\r\n.!;'))
def omission(want,orig):
    a=thin(want);b=thin(orig)
    if len(a.split())<2 or not any(verbal(w)for w in a.split()):return False
    if any(w in a.split()for w in ('если','лишь','только','кроме','когда')):return False
    if b.startswith(a+' ') or b.startswith(a+', '):
        return bool(re.fullmatch(r'(?:только по|только при|лишь при|при условии|при наличии|при предъявлении|при предоставлении|если|кроме|за исключением|в случае) [^,;]{3,150}',b[len(a):].strip(', ')))
    return bool(re.fullmatch(r'(?:если|только если|лишь при|при наличии|при предъявлении|при выполнении|в случае) [^,;]{3,150}, (?:то )?'+re.escape(a),b))
def roots(cells):
    return {c[1][:min(5,len(c[1]))]for c in cells if word(c)}
def extra(row,source,bag):
    l,h,text,cells=row
    matches=[]
    for i in range(len(cells)-1,0,-1):
        if cells[i][1]not in ('и','а','но',','):continue
        if cells[i-1][1]==',':continue
        tail=cells[i:]
        if not any(verbal(x[1])for x in tail if word(x)):continue
        novel=roots(tail)-bag
        if len(novel)<2 or roots(tail)&bag:continue
        if any(len(p[3])==i and all(shape(a)==shape(b)for a,b in zip(cells,p[3]))for p in source):
            matches.append((cells[i][2],cells[-1][3],'unsupported_addition'))
    return matches[0]if len(matches)==1 else None
def _decide(a,d):
    if not a.strip()or not d.strip()or len(a)>2500 or len(d)>24000:return
    if '?'in a or '?'in d or re.search(BLOCK,norm(a))or re.search(BLOCK,norm(d)):return
    left=pieces(a);right=pieces(d)
    if not left or not right or len(left)*len(right)>4096:return
    if any(re.search(r',\s*(?:а|но|зато|однако)\s',t)and re.search(r'\bне\b',t)for t in (norm(a),norm(d))):return
    if sum(len(x[3])for x in left)*sum(len(x[3])for x in right)>100000:return
    bag=set().union(*(roots(x[3])for x in right))
    result=[];supported=0;later=[]
    for row in left:
        l,h,text,cells=row
        outcomes={};missing=False
        for _,_,other,ref in right:
            outcome=compare(cells,ref)
            if outcome is not None:
                signature=tuple(map(shape,ref))
                outcomes[signature]=tuple(outcome)
            elif omission(text,other):missing=True
        if len(outcomes)>1:
            first=1 if cells[0][1]in ('в','с','до','за','на','к','по','после')else 0
            if first>=len(cells)or cells[first][0]not in ('time','date','clock','year'):return
            prefix=tuple(map(shape,cells[:first+1]))
            outcomes={k:v for k,v in outcomes.items()if k[:first+1]==prefix}
            if len(outcomes)!=1:return
        if outcomes:
            items=next(iter(outcomes.values()))
            if missing and items:return
            result.extend(items);supported+=not bool(items)
        elif missing:result.append((l,h,'omission'))
        elif (x:=extra(row,right,bag)):result.append(x)
        else:later.append(row)
    for l,h,text,cells in later:
        atoms=roots(cells)
        if not supported or len(atoms)<2 or atoms&bag or not any(verbal(x[1])for x in cells if word(x)):return
        if any(x[0]in ('only','neg','scope')for x in cells):return
        result.append((l,h,'unsupported_addition'))
    out=[]
    for l,h,t in sorted(result):
        v=.90 if t in ('omission','unsupported_addition')else .95
        if l<0 or h>=len(a) or h<l or out and out[-1]['end']>=l:return
        out.append(dict(start=l,end=h,type=t,risk=v,confidence=v))
    return out
def resolve(a,d):
    try:return _decide(a,d)
    except ValueError:return None
