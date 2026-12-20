"""Hard positives AND hard negatives for unsupported changes inside natural paraphrases.

The same altered answer is paired with two contexts: the original source
does not contain the new evidence, the augmented source does. This prevents
a cue such as a quantifier, a reported opinion, or the new surface form of
a name alone from predicting the label. Base grounding is weak supervision.
"""
from __future__ import annotations
import hashlib,random,re,collections,math
from tools.corpus38 import D,ROOT,get,protections,signature,pack,write_obj
from tools.synth38 import edit_result
from tools.data_quality import document_keys
from spanver.fact38 import checksum,segments

SEED=388881
NUMBER=re.compile(r'(?<![\w\[])(?:1[0-9]{3}|20[0-9]{2}|[1-9][0-9]{0,3})(?![\w\]])')
NAME=re.compile(r"(?<![\w-])[А-ЯЁ][а-яё]{3,}(?:-[А-ЯЁ][а-яё]{3,})?(?![\w-])")
NEVER=set("Кроме Однако После Само Самая Самые Также Хотя Потому Среди Если Исключение Таким Именно Перед После Согласно Известно Первый Поэтому Многих Несмотря Документ Например Более Между Основная".split())
CHANGES=[
 ('впервые','повторно'),('наиболее','наименее'),('успешно','безуспешно'),('увеличился','уменьшился'),
 ('позднее','ранее'),('раньше','позже'),('большую','малую'),('старший','младший'),('успех','провал'),
 ('никогда не','всегда'),('более','менее'),('принадлежит','не принадлежит'),('состоял','не состоял'),
 ('северной','южной'),('западной','восточной'),('первый','последний'),('первая','последняя'),
 ('юге','севере'),('левом','правом'),('основал','ликвидировал'),('ранее','позднее'),
 ('поддерживал','критиковал'),('много','мало'),('являлся','не являлся'),('является','не является'),
 ('была','не была'),('был','не был'),('были','не были'),('может','не может'),('включая','исключая'),
 ('после','до'),('появился','исчез'),('произошло','не произошло'),('возможность','невозможность')]
R={a:b for a,b in CHANGES}
SWAP=re.compile(r'\b(?:'+'|'.join(sorted(R,key=len,reverse=True))+r')\b')
PAIRS=[
 ('Именно так этот случай описывали в школьных учебниках ещё пятьдесят лет назад.','Полвека назад это описание уже приводили в учебниках для школьников.'),
 ('Однако за пределами страны об этом впервые узнали гораздо позднее.','Это стало известно за рубежом лишь спустя значительное время.'),
 ('Для местных жителей это стало событием года.','Жители этих мест назвали случившееся главным событием за весь год.'),
 ('Впоследствии об этом даже сняли документальную ленту.','Позднее этой истории посвятили документальный фильм.'),
 ('К середине прошлого века это было известно почти исключительно специалистам.','В середине минувшего столетия об этом знали главным образом в профессиональных кругах.'),
 ('Многие современники, напротив, были разочарованы таким поворотом событий.','Подобное развитие событий вызвало разочарование у многих людей того времени.'),
 ('Об этом писал в своих воспоминаниях один из ближайших друзей семьи.','В мемуарах близкого друга этой семьи сохранился рассказ о случившемся.'),
 ('Интересно, что сначала это вызвало недовольство городской администрации.','Изначально городские власти отнеслись к этому неодобрительно.'),
 ('Сегодня с этим знакомят на первом же занятии в большинстве университетов.','В наше время большинство университетов рассматривает эту тему уже на первом уроке.'),
 ('Сторонники другой версии до сих пор оспаривают это объяснение.','Приверженцы альтернативной версии не согласны с указанным объяснением и по сей день.'),
 ('Именно с этим исследователи связывают наступившее вскоре затишье.','Последующее затишье исследователи объясняют именно этим обстоятельством.'),
 ('Ещё долгое время очевидцы рассказывали об этом по-разному.','Свидетельства очевидцев об этом ещё долго не совпадали.'),
 ('Дата была выбрана по настоянию местных властей.','На этом дне настояли представители местной власти.'),
 ('В научной среде это принято считать редчайшим исключением.','Среди учёных распространено мнение, что это крайне редкое исключение.'),
 ('Неудивительно, что об этом регулярно пишут зарубежные журналисты.','В иностранной прессе это освещается регулярно, что вполне естественно.'),
 ('Мало кто знает, что прежде за это полагалось денежное вознаграждение.','Информация о том, что за это раньше выплачивали премию, малоизвестна.'),
 ('Наиболее убедительное объяснение предложили уже после открытия архивов.','После того как архивы открыли, было предложено самое убедительное объяснение.'),
 ('В конце концов именно это и стало поводом для целой серии публичных дискуссий.','Итогом стала серия открытых обсуждений, поводом для которых послужило указанное обстоятельство.'),
 ('Большинство исследователей сходится во мнении, что такой исход был неизбежен.','По мнению большей части исследователей, избежать подобного исхода было нельзя.'),
 ('В обычной жизни, впрочем, подобное бывает гораздо чаще, чем принято думать.','Это встречается в быту заметно чаще, чем полагают.'),
 ('На практике, однако, из этого правила есть множество исключений.','В действительности правило допускает немало исключений.'),
 ('Нетрудно понять, почему эта история так полюбилась детям.','Популярность этой истории среди детей вполне объяснима.'),
 ('Примечательно, что впервые об этом написали всего в одной газете.','Первое упоминание об этом в печати появилось лишь в одной из газет.'),
 ('Поэтому многие и сегодня считают такое решение ошибочным.','По этой причине решение по-прежнему представляется многим ошибкой.'),
 ('На мой взгляд, это самый впечатляющий пример за всю историю.','Автор очерка называет его наиболее впечатляющим примером за всю историю.'),
 ('Таким образом, изменения практически не коснулись остальной части региона.','В итоге другие части этого региона остались почти без изменений.'),
 ('Этот эпизод красноречиво иллюстрирует растущий интерес публики к теме.','По этому случаю видно, что интерес публики к данной теме усиливается.'),
 ('Как ни странно, за следующие десять лет число таких случаев удвоилось.','Удивительно, что за последующее десятилетие таких случаев стало в два раза больше.'),
 ('Именно благодаря этой особенности удалось сократить расходы почти на треть.','Экономия составила без малого треть прежних затрат благодаря упомянутой особенности.'),
 ('С тех пор доработками занимается небольшая группа добровольцев.','Дальнейшую доработку с этого момента ведут несколько волонтёров.'),
 ('Даже сегодня это остаётся самым трудным этапом.','До сих пор наибольшие сложности связаны с данным этапом.'),
 ('Любопытно, что об этом совершенно не упоминается в официальной биографии.','Примечательно отсутствие всяких сведений об этом в официальной биографии.'),
]

def changes(text,d,rng,other):
    record=[]
    for m in NUMBER.finditer(text):
        old=int(m[0])
        if m[0]not in d:continue
        delta=rng.choice((1,3,5,10,20))
        new=str(old+delta if old<delta or rng.getrandbits(1)else old-delta)
        if new not in d:record.append((m,new,'number'))
    for m in NAME.finditer(text):
        if m[0]in NEVER or m[0]not in d:continue
        if m.start()==0 and text.count(m[0])==1:continue
        pool=other.get(m[0][-1],[])
        if not pool:continue
        for _ in range(10):
            w=rng.choice(pool)
            if w.lower()not in d.lower()and w.lower()not in text.lower():
                record.append((m,w,'entity'));break
    for m in SWAP.finditer(text):
        if text[max(0,m.start()-3):m.start()]!='не ':record.append((m,R[m[0]],'contradiction'))
    rng.shuffle(record)
    return record

def generate(a,d,rng,names):
    edits=[];sent=list(segments(a))
    if not 4<=len(sent)<=10:return
    openings=[]
    for i,(l,r)in enumerate(sent):
        if r-l<40:continue
        ops=changes(a[l:r],d,rng,names)
        if not ops:continue
        m,v,t=ops[0]
        openings.append((l+m.start(),l+m.end(),v,t))
    rng.shuffle(openings)
    count=rng.choice([1,1,2,2,2,3,4])
    phrases=rng.sample(PAIRS,k=count)
    inject=rng.choice([0,0,1,1,1,2])
    n=min(max(0,count-inject),len(openings))
    used=openings[:n]
    extra=min(count-len(used),2)
    modified=used[:]
    proof=[]
    for i in range(extra):
        point=rng.choice([l for l,_ in sent[1:]]+[len(a)])
        if any(l==point for l,r,v,t in modified):continue
        v,p=phrases[i]
        if rng.random()<.37:v,p=p,v
        modified.append((point,point,v,'unsupported_addition'))
        proof.append(p)
    if not modified:return
    s='';prev=0;changed=[]
    for l,r,value,tag in sorted(modified):
        if l<prev:return
        prefix=' ' if l==r==len(a) else ''
        s+=a[prev:l]+prefix
        start=len(s)
        s+=value
        changed.append((start,len(s)-1,tag))
        if l==r and r!=len(a):s+=' '
        prev=r
    s+=a[prev:]
    # Make a matching support counterexample for exactly those new sentences
    # that have been edited in the answer. For tense/name edits the edited
    # claim is independently present in the supplement or erratum.
    for x,y in segments(s):
        if any(k in ('entity','number','contradiction')and x<=l<y for l,r,k in changed):
            proof.append(s[x:y])
    if not proof:return
    rng.shuffle(proof)
    full=[d,*proof]
    rng.shuffle(full)
    context='\n\n'.join(full)
    x=edit_result(dict(domain='rewrite',document_text=d),s,changed,'unsupported rewrite')
    if not x or len(x['spans'])!=len(changed):return
    y=edit_result(dict(domain='rewrite',document_text=context),s,[],'matching supplementary note')
    return x,y

def main():
    pool=[x for x in get('diverse') if not x['spans']]
    forbidden=protections()
    for k in ('challenge','authored','contrast'):
        for x in get(k):
            forbidden.update(document_keys(x)|{signature(x['document_text']),signature(x['model_output'])})
    other=collections.defaultdict(set)
    for x in pool:
        for m in NAME.finditer(x['model_output']):
            if m[0]not in NEVER:other[m[0][-1]].add(m[0])
    words={k:sorted(v)for k,v in other.items()}
    rng=random.Random(SEED)
    out=[]
    counts=collections.Counter()
    for x in pool:
        p=generate(x['model_output'],x['document_text'],rng,words)
        if not p or any((document_keys(row)|{signature(row['document_text']),signature(row['model_output'])})&forbidden for row in p):continue
        out.extend(p)
        counts.update(s['type']for s in p[0]['spans'])
    assert len(out)>300
    summary=pack('rewrite',out)
    write_obj(D/'contrastive.json',dict(inputs='diverse training only',seed=SEED,types=dict(counts),
         label_quality='weak; C1 around exact edits. Matching evidence is added, conflicting original evidence may coexist. Not an evaluation set.',
         source=checksum(__file__),outputs={'rewrite':summary}))
    print(summary,counts,flush=True)

if __name__=='__main__':main()
