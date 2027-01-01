"""Preserve small, unambiguous corrections before rule53's answer-wide decisions."""
import re
from . import logic65 as fix
from . import evidence34 as ev
TOKEN=re.compile(r'\d+(?:[.,]\d+)?|[^\W\d_]+|[%₽$€£¥°]',re.UNICODE)
UNITS=set(('мм см дм м км мкм нм кг г мг т ц л мл мкг шт мин ч сек с мс ккал кдж вт квт мвт в кб мб гб тб кбит мбит гбит кмч га '
           'руб рубля рублей р доллар долларов доллара евро фунтов юаней процентов процента процент лет года год часов час часа '
           'минут минута минуту минуты секунд секунда секунд лет сутки суток дня дней день месяцев месяца месяц недели недель неделю '
           'тонн тонны тонна литр литров литра метр метров метра километр километров километра грамм граммов грамма килограмм '
           'килограммов километрах кельвинов градусов ° % ₽ $ € £ ¥').split())
CALENDAR=set(('январь февраль март апрель май июнь июль август сентябрь октябрь ноябрь декабрь января февраля марта апреля мая июня '
              'июля августа сентября октября ноября декабря январе феврале марте апреле мае июне июле августе сентябре октябре ноябре '
              'декабре понедельник вторник среда среду четверг пятница пятницу суббота субботу воскресенье утром вечером днем ночью '
              'вчера сегодня завтра').split())
OPPOSITES=('разрешен запрещен','разрешена запрещена','разрешено запрещено','разрешены запрещены','можно нельзя',
           'разрешается запрещается','выше ниже','больше меньше','дороже дешевле','менее более','минимум максимум',
           'закрыт открыт','закрыта открыта','закрыто открыто','закрыты открыты','одобрено отклонено','активен неактивен',
           'доступен недоступен','доступна недоступна','доступно недоступно','требуется запрещается','продлен сокращен',
           'включен отключен','включена отключена','включено отключено','включены отключены','есть нет','да нет',
           'начать закончить','север юг','запад восток','увеличился уменьшился','увеличилась уменьшилась','рост снижение',
           'вырос снизился','выросла снизилась','увеличить уменьшить','работает закрыт','прошел провалил','до после')
ANT={frozenset(x.split()) for x in OPPOSITES}
def canon(s):
    return ' '.join(s.casefold().replace('ё','е').split())
def is_word(c):return c.isalnum() or c=='_'
def literal(text,doc):
    if not text:return False
    end=len(text)
    j=doc.find(text)
    while j!=-1:
        k=j+end
        ok=not (j and is_word(text[0]) and is_word(doc[j-1]) or k<len(doc) and is_word(text[-1]) and is_word(doc[k]))
        if ok:
            if text[0].isdigit() and j>=2 and doc[j-1] in ',.' and doc[j-2].isdigit():ok=False
            if text[-1].isdigit() and k+1<len(doc) and doc[k] in ',.' and doc[k+1].isdigit():ok=False
            if text[-1].isdigit() and k<len(doc) and doc[k] in '%₽$€£¥°':ok=False
        if ok:return True
        j=doc.find(text,j+1)
    return False
def normalized(t):
    if t[0].isdigit():return fix.decimal(t)
    return t.casefold().replace('ё','е')
def kind(x,y):
    a,b=normalized(x),normalized(y)
    if x[0].isdigit() and y[0].isdigit():return 'number'
    if a in CALENDAR and b in CALENDAR:return 'temporal'
    if a in UNITS and b in UNITS:return 'number'
    if frozenset((a,b)) in ANT:return 'contradiction'
    if x[0].isupper() and y[0].isupper() and a!=b:return 'entity'
    return None
def mismatch(orig,keys,other,alt):
    n,m=len(keys),len(alt)
    if n==m and n>=3:
        i=next((k for k in range(n) if keys[k]!=alt[k]),None)
        if i is not None and keys[i+1:]==alt[i+1:]:
            token=kind(orig[i][0],other[i][0])
            if token:return i,token
    if abs(n-m)==1 and min(n,m)>=2:
        long,short=(keys,alt) if n>m else (alt,keys)
        for i,t in enumerate(long):
            if t in ('не','нет') and long[:i]+long[i+1:]==short:
                if i<n:return i,'contradiction'
    return None
def distinct(raw,answer,document):
    if len(answer)>2500 or len(document)>24000:return None
    if literal(canon(answer),canon(document)):return []
    if raw and all(x.get('risk') in (.94,.95,.96,.98) and x.get('type') in
        ('number','temporal','entity','contradiction') for x in raw):
        direct=ev.direct(answer,document)
        if direct is not None and direct==raw:
            return fix.rule53.merge_adjacent(direct,1,None)
    parts=ev.claims(answer)
    body=ev.claims(document)
    if not parts or not body or len(parts)*len(body)>4096:return None
    groups={}
    exact=set()
    for _,_,s in body:
        ts=list(TOKEN.finditer(s))
        words=tuple(normalized(t[0]) for t in ts)
        if not words:continue
        groups.setdefault(len(ts),[]).append((ts,words))
        exact.add(words)
    out=[]
    for a,b,s in parts:
        ts=list(TOKEN.finditer(s));n=len(ts)
        words=tuple(normalized(t[0]) for t in ts)
        if not words:return None
        if words in exact:continue
        if n<2:return None
        matches=set()
        for j in (n-1,n,n+1):
            for orig,alt in groups.get(j,()):
                item=mismatch(ts,words,orig,alt)
                if item:matches.add(item)
                if len(matches)>1:return None
        if len(matches)!=1:return None
        idx,label=matches.pop()
        token=ts[idx]
        out.append(ev.span(a+token.start(),a+token.end()-1,.95,label))
    return fix.rule53.merge_adjacent(out,1,None)
