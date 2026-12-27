"""Artificial, balanced document interventions. No external inputs."""
from collections import Counter
import hashlib,json
GROUPS=('number','date','roles','sequence','polarity','condition','omitted','binding')
FORMS=('quote','paraphrase','context','unicode','noise_first','noise_last','long_first','long_last')
TRANSITIONS=((0,1),(1,2),(2,3),(4,5),(6,7),(0,6),(0,7))
# Fictitious sites. The two document and answer states remain paired for every surface form.
SITES=(
 ('Исток','Скала',17,29,'марта','первая','вторая'),
 ('Парус','Берег',36,38,'апреля','дежурная','выездная'),
 ('Рубеж','Бриз',45,56,'июня','южная','северная'),
 ('Квартал','Роща',65,69,'июля','основная','резервная'),
 ('Спутник','Маяк',76,87,'сентября','западная','восточная'),
 ('Зенит','Плато',98,105,'октября','дневная','ночная'))
NEUTRAL=('Описание архива. Обложки в каталоге расположены по алфавиту. '
    'На полях напечатаны указатели разделов. Для вклеек сохранён отдельный карман. '
    'Рядом с оглавлением помещён список сокращений. ')
PADDING=''.join('Лист '+str(n+1)+'. '+NEUTRAL+'\n' for n in range(131))
def clause(g,i,bit,noise=False):
    place,other,u,v,month,x,y=SITES[i]
    if noise:place=other
    p='«'+place+'»'
    site='На участке '+p
    nb=(u,v)[bit]
    other_n=(v,u)[bit]
    date=(str(4+i),str(18+i))[bit]+' '+month
    if g=='number':
        literal=f'{site} приняли ровно {nb} заявок.'
        paraphrase=f'Число принятых на участке {p} заявок составило {nb}.'
    elif g=='date':
        literal=f'Открытие участка {p} состоялось {date}.'
        paraphrase=f'Участок {p} открылся {date}.'
    elif g=='roles':
        left,right=(x,y) if not bit else (y,x)
        # Each agent is grammatically feminine, with the same dative and genitive form.
        dative={'первая':'первой','вторая':'второй','дежурная':'дежурной','выездная':'выездной',
         'южная':'южной','северная':'северной','основная':'основной','резервная':'резервной',
         'западная':'западной','восточная':'восточной','дневная':'дневной','ночная':'ночной'}
        literal=f'{site} {left} бригада передала печать {dative[right]} бригаде.'
        paraphrase=f'{site} {right} бригада получила печать от {dative[left]} бригады.'
    elif g=='sequence':
        word=('до','после')[bit]
        adverb=('позже','раньше')[bit]
        literal=f'{site} проверку провели {word} разгрузки.'
        paraphrase=f'{site} разгрузка прошла {adverb} проверки.'
    elif g=='polarity':
        rule=('разрешена','запрещена')[bit]
        modal=('можно','нельзя')[bit]
        literal=f'Фотосъёмка на участке {p} {rule}.'
        paraphrase=f'{site} {modal} фотографировать.'
    elif g=='condition':
        if not bit:
            literal=f'На участок {p} посетителей пускают только с пропуском.'
            paraphrase=f'Для входа посетителя на участок {p} пропуск обязателен.'
        else:
            literal=f'На участок {p} посетителей пускают и без пропуска.'
            paraphrase=f'Для входа посетителя на участок {p} пропуск не требуется.'
    elif g=='omitted':
        # The alternative is absent, not contradicted. Neither act entails the other.
        a,b=(('поставили скамейку','установили скамейку'),('разбили клумбу','устроили клумбу'))[bit]
        literal=f'{site} {a}.'
        paraphrase=f'{site} {b}.'
    elif g=='binding':
        literal=f'{site} в синей папке {nb} листов, а в серой {other_n}.'
        paraphrase=f'{site} серая папка содержит {other_n} листов, синяя — {nb}.'
    else:raise KeyError(g)
    return literal,paraphrase

def block(g,i,form,d,a):
    assert g in GROUPS and form in FORMS and d in (0,1) and a in (0,1)
    fact=clause(g,i,d)[0]
    quote,paraphrase=clause(g,i,a)
    note1='Сведения внесены в журнал.'
    note2='На обложке журнала есть штамп.'
    task='В журнале описана единственная передача печати на каждом упомянутом участке. ' if g=='roles' else ''
    initial=note1+' '+task+fact+' '+note2
    text=initial
    start=end=''
    claim=quote
    if form in ('paraphrase','context','unicode'):claim=paraphrase
    if form in ('context','unicode'):
        sep=' ' if form=='context' else '\r\n'
        start=note1+sep
        end=sep+note2
    if form=='unicode':
        # Only layout changes. The document is unchanged.
        claim=claim.replace(' ','\u00a0')
    if form in ('noise_first','noise_last'):
        # The same distractor is used for all four members of this square.
        extra=clause(g,i,i%2,True)[0]
        text=(extra+' '+initial) if form=='noise_first' else (initial+' '+extra)
    if form in ('long_first','long_last'):
        text=initial+'\n'+PADDING if form=='long_first' else PADDING+initial
        assert 24000<len(text)<32000
    answer=start+claim+end
    if form not in ('paraphrase','context','unicode'):
        assert (answer in text)==(d==a)
    assert clause(g,i,1-d)[0] not in text
    assert text.count(fact)==1 and (form=='unicode')==('\u00a0' in answer)
    spans=[]
    if a!=d:spans=[dict(start=len(start),end=len(start)+len(claim)-1,type='unsupported_addition',text=claim)]
    if spans:assert answer[spans[0]['start']:spans[0]['end']+1]==claim
    uid='-'.join([g,str(i),form,str(d),str(a)])
    return dict(pair_id=uid,group=g,site=i,form=form,doc_state=d,answer_state=a,
                document_text=text,model_output=answer,spans=spans)
def cases():
    return [block(g,i,f,d,a) for g in GROUPS for i in range(6) for f in FORMS for d in range(2) for a in range(2)]
def digest(x):
    data=json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
    return hashlib.sha256(data).hexdigest()
def audit(rows):
    assert len(rows)==1536 and len({r['pair_id'] for r in rows})==1536
    assert len({(r['model_output'],r['document_text']) for r in rows})==1536
    assert sum(len(r['spans']) for r in rows)==768
    for start in range(0,len(rows),4):
        batch=rows[start:start+4]
        assert [len(x['spans']) for x in batch]==[0,1,1,0]
        answer=[r['model_output'] for r in batch]
        doc=[r['document_text'] for r in batch]
        assert answer[0]==answer[2] and answer[1]==answer[3] and answer[0]!=answer[1]
        assert doc[0]==doc[1] and doc[2]==doc[3] and doc[0]!=doc[2]
    return dict(groups=list(GROUPS),forms=list(FORMS),sites=len(SITES),n=len(rows),positives=768,hash=digest(rows),
       texts=digest([[r['model_output'],r['document_text']] for r in rows]),
       gold=digest([r['spans'] for r in rows]),source_lengths=[min(len(r['document_text']) for r in rows),
       max(len(r['document_text']) for r in rows)])
if __name__=='__main__':print(audit(cases()))
