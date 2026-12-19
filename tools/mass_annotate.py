"""Compose Russian answers and record the changed facts. See 19-guide.md."""
import re
from tools.mass_source import digest
from tools.mass_review import stems
from spanver.claim_inference import claims

# Source facts say what is in the document. Substitutions are deliberately counterfactual.
MODAL={'может':'не может','могут':'не могут','можно':'нельзя','должен':'не должен',
       'должна':'не должна','должны':'не должны','нельзя':'можно','разрешено':'запрещено',
       'допускается':'запрещается','необходимо':'необязательно','обязан':'не обязан','обязаны':'не обязаны'}
CITIES='Москва Прага|Москвы Праги|Москве Праге|Москву Прагу|Петербург Владивосток|Петербурга Владивостока|Киев Новосибирск|Лондон Бристоль|Лондоне Бристоле|Париж Лиссабон|Париже Лиссабоне|Берлин Гамбург|Берлине Гамбурге|Рим Милан|Рима Милана|Киеве Минске'
COUNTRIES='СССР ГДР|США ОАЭ|ЕС СНГ|РФ КНР|России Италии|Россия Италия|Россию Италию|Россией Италией|Российской Французской|Российская Французская|Германии Австрии|Германия Австрия|Англии Швеции|Англия Швеция|Франция Испания|Франции Испании|Японии Кореи|Великобритании Португалии|Китая Вьетнама|Китае Вьетнаме|Испании Норвегии|Европы Африки|Европе Африке|Канады Австралии|Америке Азии|Америки Азии|Украины Аргентины|Китай Вьетнам|Индии Индонезии|Италии Португалии|Польше Сербии|Сибири Карелии|Австралии Швейцарии|Мексики Канады|Греции Румынии'
PERSON='Александр Дмитрий|Александра Дмитрия|Пётр Николай|Петр Николай|Петра Николая|Иван Андрей|Ивана Андрея|Николай Алексей|Николая Алексея|Сергей Василий|Сергея Василия|Михаил Максим|Михаила Максима|Джон Гарри|Георг Фридрих|Карл Эдуард|Карла Эдуарда|Владимир Павел|Владимира Павла|Генрих Конрад|Людовик Франциск|Джеймс Ричард|Екатерина Анна|Екатерины Анны|Анна Мария|Анны Марии|Мария Анна|Марии Анны|Алексей Юрий|Дмитрий Сергей|Генри Ричард|Наполеон Вильгельм|Гитлер Муссолини|Ленина Сталина|Андрей Роман|Томас Эдвард|Уильям Филипп'
NAMES={}
for pair in (CITIES+'|'+COUNTRIES+'|'+PERSON).split('|'):
    a,b=pair.split()
    NAMES[a]=b
    NAMES.setdefault(b,a)
VERB=re.compile(r'\b(?:был[аои]?|явля(?:ется|ются|лся|лась|лись)|входит|входят|имеет|имеют|включает|включают|стал[аио]?|находится|находятся|представля(?:ет|ют)|использу(?:ет|ют)ся|получил[аои]?|составля(?:ет|ют|л|ла|ли|ло)|позволя(?:ет|ют)|относ(?:ится|ятся)|счита(?:ется|ются)|существу(?:ет|ют)|занима(?:ет|ют)|возникл[аои]?|возник|принадлежит|приводит)\b',re.I)
NUM=re.compile(r'(?<![\w.,/–—\-])(?:[1-9]\d{1,5})(?!\w|[.,]\d|[/–—\-])')
CAP=re.compile(r'\b[А-ЯЁ][а-яёА-ЯЁ]{1,}\b')
MOD=re.compile(r'\b(?:'+'|'.join(MODAL)+r')\b',re.I)
LABEL={'number':('number','Contradiction'),'entity':('entity','Contradiction'),
       'modal':('scope','Contradiction'),'negative':('contradiction','Contradiction'),
       'withdraw':('unsupported_addition','Unconfirmed'),'invention':('unsupported_addition','Unconfirmed'),
       'partial':('omission','Partial'),'missing':('omission','Missing'),
       'refusal':('omission','Oversight')}
BUDGET={'modal':100,'entity':110,'double':40,'withdraw':100,'number':125,'negative':120,
        'invention':60,'partial':160,'missing':45,'refusal':40,'clean':1180,'valid_refusal':120}
MIN=1000
def stable(a):
    return int(digest(a)[:8],16)
def change(a,d,kind):
    pattern={'number':NUM,'entity':CAP,'modal':MOD,'negative':VERB}[kind]
    for m in pattern.finditer(a):
        old=m.group()
        left=a[:m.start()]
        if not re.search(r'\b'+re.escape(old)+r'\b',d,re.I):
            continue
        if kind=='number':
            v=int(old)
            if v<10 or (v>100 and v<1000 and re.search(r'\d\s*$',left)):
                continue
            if re.search(r'\b(?:около|от|до|более|менее|свыше|порядка|почти|примерно)\s*$',left,re.I):
                continue
            new=str(v+(1 if 1000<=v<=2100 else (3 if v%2 else 7)))
        elif kind=='entity':
            if old not in NAMES:
                continue
            new=NAMES[old]
            if new.casefold() in d.casefold() or new in a:
                continue
        else:
            if re.search(r'\b(?:не|никогда|вряд ли|ни|разве)\s*$',left,re.I) or re.search(r'\bне\s+\w+\s*$',left,re.I):
                continue
            if kind=='modal':
                new=MODAL[old.lower()]
            else:
                if not left.strip() or not old.islower() or re.match(r'\s+(?:ли|не|ни)\b',a[m.end():]):
                    continue
                new='не '+old
            if old[0].isupper():
                new=new[:1].upper()+new[1:]
        if re.search(r'\b'+re.escape(new)+r'\b',d,re.I):
            continue
        b=left+new+a[m.end():]
        if kind in ('modal','negative'):
            # Mark the affected proposition, not unrelated adjacent sentences.
            loc=next(((l,r) for l,r,t in claims(b) if l<=m.start()<=r),None)
            if not loc or loc[1]-loc[0]<18:
                continue
            l,r=loc
        else:
            l,r=m.start(),m.start()+len(new)-1
        return b,(l,r),old,new
    return None

def remove_evidence(s,d,others):
    bag=stems(s)
    units=claims(d)
    if len(bag)<5 or len(units)<3:
        return None
    ratio=lambda words,ref:len(words&ref)/max(1,len(words))
    peak,l,r=max((ratio(bag,stems(t)),l,r) for l,r,t in units)
    if peak<.85:
        return None
    trimmed=(d[:l].rstrip()+' '+d[r+1:].lstrip()).strip()
    remain=stems(trimmed)
    if len(trimmed)<220 or ratio(bag,remain)>.48 or len(bag-remain)<3:
        return None
    if any((stems(t)&stems(d))-remain for t in others):
        return None
    return trimmed

def extra(seed,d):
    year=1920+seed%99
    size=21+seed%271
    invented=[
        f'Позднее была создана отдельная комиссия из {size} специалистов.',
        f'Эта информация впервые была опубликована в {year} году.',
        f'По этому вопросу состоялось {size} открытых заседаний.',
        f'В {year} году об этом сняли документальный фильм.',
        f'По итогам исследования опубликовали сборник из {size} статей.',
        f'В {year} году этому посвятили международную конференцию.',
        f'Подробное описание этого случая занимает {size} страниц.',
        f'В {year} году об этом вышел специальный выпуск журнала.',
        f'По этой теме было подготовлено {size} научных докладов.',
        f'Вопрос подробно изучался в {size} университетах.']
    t=invented[(seed//17)%len(invented)]
    if any(x in d for x in re.findall(r'\d+',t)) or len(stems(t)-stems(d))<3:
        return None
    return t

def label(kind,l,r,t):
    key,src=LABEL[kind]
    return dict(start=l,end=r,text=t,type=key,type_src=src)

def compose(d,qa,kind):
    seed=stable(d)
    original=d
    pairs=sorted(qa,key=lambda t:digest(t[1]))
    if not pairs:
        return
    if kind=='clean' and len(pairs)<2:
        return
    if kind=='partial' and len(pairs)<3:
        return
    if kind=='missing' and len(pairs)<2:
        return
    selected=pairs[:min(len(pairs),2+seed%2)]
    if kind=='clean' and seed%4==0:
        selected=pairs[:1]
    edits={}
    whole=None
    asked=selected
    if kind in ('partial','missing'):
        # Omission requires a distinct requested fact not already entailed by a retained one.
        for missing in pairs:
            kept=[p for p in pairs if p!=missing]
            facts=stems(missing[2])-stems(missing[1])
            if not facts or not facts-stems(' '.join(p[2] for p in kept)):
                continue
            if any(len(stems(p[1])&stems(missing[1]))>.35*max(1,len(stems(missing[1]))) for p in kept):
                continue
            selected=kept[:2] if kind=='partial' else kept[:1]
            asked=selected+[missing] if kind=='partial' else [missing]
            whole=kind
            break
        if not whole:
            return
    elif kind in ('refusal','valid_refusal'):
        asked=pairs[:1]
        q=asked[0][1].rstrip('?').strip()
        prefix=['Документ не даёт ответа на вопрос','В материале нет данных по вопросу',
                'По приведённому тексту нельзя ответить на вопрос','В отрывке нет сведений по вопросу'][seed%4]
        selected=[(-1,'',prefix+' «'+q+'?».')]
        whole=kind if kind=='refusal' else None
    elif kind=='withdraw':
        for cur in pairs:
            chosen=[cur]+[p for p in pairs if p!=cur][:2]
            shortened=remove_evidence(cur[2],d,[p[2] for p in chosen[1:]])
            if not shortened:
                continue
            selected=chosen[::-1] if seed%2 else chosen
            asked=selected
            edits[cur[0]]=(kind,cur[2],(0,len(cur[2])-1))
            d=shortened
            break
        if not edits:
            return
    elif kind=='invention':
        t=extra(seed,d)
        if not t:
            return
        selected=selected.copy()
        selected.insert(1+seed%len(selected),(-1,'',t))
        edits[-1]=(kind,t,(0,len(t)-1))
    elif kind!='clean':
        groups=['number','entity','negative','modal'] if kind=='double' else [kind]
        used=set()
        for code in groups:
            for p in pairs:
                i,q,a=p
                if i in edits or code in used:
                    continue
                mutation=change(a,d,code)
                if mutation:
                    b,where,old,new=mutation
                    edits[i]=(code,b,where)
                    used.add(code)
                    break
            if len(edits)==2:
                break
        if len(edits)!=(2 if kind=='double' else 1):
            return
        selected=[p for p in pairs if p[0] in edits]+[p for p in pairs if p[0] not in edits][:1+seed%2]
        if kind!='double' and seed%4==0:
            selected=selected[:1]
        selected=sorted(selected,key=lambda p:digest(str(seed)+p[1]))
        asked=selected
    out=''
    spans=[]
    for i,q,a in selected:
        if out:
            out+='\n'
        if i in edits:
            why,part,(l,r)=edits[i]
            spans.append(label(why,len(out)+l,len(out)+r,part[l:r+1]))
            out+=part
        else:
            out+=a
    if whole:
        spans=[label(whole,0,len(out)-1,out)]
    if re.search(r'(?:^|\n)(?:В как |В каких |На какой |В какой |В каком |Из каких |Какие |Что такое |Кто такой |Когда был )',out):
        return
    if len(out)<24 or len(out)>1150 or len(out)>len(d)*1.20:
        return
    return dict(document_text=d,model_output=out,query_text=' '.join(p[1] for p in asked),
                source_document_sha256=digest(original),spans=spans,source_dataset='mts_controlled_19',
                pair_id='mts19-'+digest(d+'\0'+out)[:22],split='train',clean=not spans)

def valid(r):
    a=r['model_output']
    prev=-1
    for s in r['spans']:
        l,h=s['start'],s['end']
        if not (prev<l<=h<len(a) and a[l:h+1]==s['text'] and s['text']==s['text'].strip()):
            return False
        prev=h
    return True
