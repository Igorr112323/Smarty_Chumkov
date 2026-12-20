"""Create paired Russian stress examples from the licensed auxiliary training pool.
Only the location of a generated edit is known exactly. The inherited base
answer is weakly labelled. Natural distractors can accidentally be supported.
"""
import random,re,json
from collections import defaultdict,Counter
from tools.corpus38 import get,pack,protections,signature,write_obj,D,digest,norm
from tools.scenarios38 import stories
from tools.convert_labels_v3 import convert_pair
from tools.data_quality import document_keys
from spanver.fact38 import tokens,segments,Bag,checksum,plain,stem

SEED=38123
NUMBER=re.compile(r'(?<![\w\[])\d{1,5}(?![\w\]])')
DISCOURSE=re.compile(r'\b(?:данн\w* (?:стать\w*|документ\w*|информаци\w*)|не указано|не упомин\w*|в контексте|ответить|сведени\w* о|не могу|нет информац\w*|не содерж\w*|вопрос|из текст\w*)\b',re.I)
ENTITY=re.compile(r'(?<= )[А-ЯЁ][а-яё]{3,20}(?:-[А-ЯЁ][а-яё]+)?\b')
OPPOSITES=[
 ('включает','исключает'),('можно','нельзя'),('возможна','невозможна'),
 ('может','не может'),('более','менее'),('после','до'),('есть','нет'),
 ('принимает','не принимает'),('не позволяет','позволяет'),('должен','не обязан'),
 ('могут','не могут'),('обычно','всегда'),('больше','меньше'),('снизить','повысить'),
 ('высокий','низкий'),('увеличивает','уменьшает'),('был','не был'),('были','не были'),
 ('была','не была'),('помогает','не помогает'),('требуется','не требуется'),
 ('предназначен','не предназначен'),('имеет','не имеет'),('является','не является'),
 ('наиболее','наименее'),('разрешается','запрещается'),('разрешено','запрещено'),
 ('первый','последний'),('причина','следствие'),('всех','некоторых'),
 ('необходимо','необязательно'),('составляет','превышает'),('никогда','всегда')]
REPLACEMENTS=dict(OPPOSITES+[(b,a)for a,b in OPPOSITES if not b.startswith('не ')])
MAP=re.compile(r'(?<!\w)(?:'+'|'.join(sorted(REPLACEMENTS,key=len,reverse=True))+r')\b',re.I)
OPINIONS=[
 'Многие специалисты считают это наиболее убедительным объяснением.',
 'Именно этот случай часто приводят в качестве примера в учебной литературе.',
 'Прежде такая точка зрения встречалась только в узком кругу специалистов.',
 'Исследования в этом направлении активно проводились уже в начале прошлого века.',
 'Это один из самых известных примеров такого рода в мировой практике.',
 'Данное утверждение поддерживают далеко не все исследователи.',
 'Связанные с этим расходы долгое время покрывались за счёт частных пожертвований.',
 'По этой причине от прежнего названия пришлось отказаться.',
 'Между тем большинство источников приводит совершенно иные сведения.',
 'Отчасти этим и объясняется популярность такого подхода среди молодёжи.',
 'Современные авторы связывают это с событиями конца прошлого столетия.',
 'Изначально это объясняли исключительно влиянием внешних факторов.',
 'Интерес к этой теме заметно вырос за последние несколько лет.',
 'На долю таких случаев приходится почти половина общего числа обращений.',
 'С тех пор ситуация практически не изменилась.',
 'Одной из основных причин называют недостаток финансирования.',
 'Это обстоятельство особенно важно для жителей крупных городов.',
 'Хотя этот факт широко известен, однозначной оценки он пока не получил.',
 'Есть мнение, что это поможет снизить расходы примерно на треть.',
 'В ряде стран эту практику давно запретили.']
EXTENSIONS=['и с тех пор ни разу не пересматривалось','что впервые удалось доказать экспериментально',
 'что противоречит общепринятой точке зрения','хотя такие результаты встречаются крайне редко',
 'о чём подробно писали ещё в XIX веке','после чего ситуация резко изменилась',
 'что существенно повлияло на развитие отрасли','однако на практике это удаётся лишь в половине случаев']

def modified(text,doc,group,names,rng):
    choices=[]
    source=doc.casefold()
    for m in NUMBER.finditer(text):
        if m[0] not in doc:continue
        old=int(m[0])
        val=str(old+rng.choice((1,2,4,7,10,15)))
        if val not in doc:choices.append(('number',m,val))
    for m in MAP.finditer(text):
        if text[max(0,m.start()-3):m.start()].lower()=='не ':continue
        src=m[0].casefold()
        if src not in source and rng.random()<.55:continue
        val=REPLACEMENTS[src]
        if m[0][0].isupper():val=val.capitalize()
        choices.append(('scope' if src in ('обычно','может','всех','первый')else 'contradiction',m,val))
    for m in ENTITY.finditer(text):
        word=m[0]
        if word.lower() not in source:continue
        pool=names.get((group,word[-1]),[])
        for _ in range(min(len(pool),12)):
            val=rng.choice(pool)
            if val.casefold() not in source and val.casefold() not in text.casefold():
                choices.append(('entity',m,val))
                break
    if not choices:return None
    tag,m,value=rng.choice(choices)
    return (text[:m.start()]+value+text[m.end():],m.start(),m.start()+len(value)-1,tag)

def edit_result(r,a,bad,kind):
    row=dict(domain=r['domain'],document_text=r['document_text'],model_output=a,
            spans=[dict(start=i,end=j,type=k)for i,j,k in bad],mechanism=kind)
    if bad:
        converted=convert_pair(row)
        boxes=[]
        for s in sorted(converted['spans'],key=lambda s:s['start']):
            k=s['start'],s['end']
            if boxes and boxes[-1]['end']>=k[0]:return None
            assert 0<=s['original_start']<=s['original_end']<len(a)
            boxes.append({u:s[u]for u in ('start','end','type','original_start','original_end')})
        row['spans']=boxes
    return row

def build(rows,rng):
    clean=[r for r in rows if not r['spans'] and 36<len(r['model_output'])<=1300 and len(r['document_text'])<=16500]
    names=defaultdict(list)
    inverted=defaultdict(list)
    nameset=set()
    pool=defaultdict(list)
    cache={}
    for i,r in enumerate(clean):
        a=r['model_output']
        key=r['domain']
        for m in ENTITY.finditer(a):
            if m[0]not in nameset:
                names[key,m[0][-1]].append(m[0]);nameset.add(m[0])
        for l,u in segments(a):
            text=a[l:u]
            if not (40<len(text)<260 and text[0].isupper()and text.endswith('.')and not DISCOURSE.search(text)):continue
            q=Bag(plain(text),cache)
            if len(q.bag)<4:continue
            pool[key].append((i,text,q.bag))
            for w in sorted(q.bag):
                if len(w)>3:inverted[key,w].append(len(pool[key])-1)
    def donor(i,source,q,group):
        votes=Counter()
        for w in sorted(q.bag):
            nearby=inverted.get((group,w),[])
            if not len(nearby) or len(nearby)>120:continue
            for j in nearby:votes[j]+=1
        for j,_ in votes.most_common(48):
            owner,t,bag=pool[group][j]
            if owner!=i and len(bag-source.bag)>max(2,len(bag)*.40):
                return t
    rows_out=[]
    ids=list(range(len(clean)));rng.shuffle(ids)
    for idx,i in enumerate(ids):
        r=clean[i]
        doc=r['document_text'];a=r['model_output']
        group=r['domain']
        parts=[a[l:u] for l,u in segments(a)]
        if not parts or any(len(u)<5 for u in parts):continue
        actions=['mutation','related','opinion','extension']
        rng.shuffle(actions)
        if idx%3!=0:actions.insert(0,'mutation')
        new=None
        for action in dict.fromkeys(actions):
            partial=[]
            if action=='mutation':
                change=[(k,modified(line,doc,group,names,rng))for k,line in enumerate(parts)]
                change=[(k,z)for k,z in change if z]
                if not change:continue
                rng.shuffle(change)
                ids2=dict(change[:1+int(rng.random()<.37)])
                different=''
                for k,line in enumerate(parts):
                    if k:different+=' '
                    if k in ids2:
                        line,l,u,tag=ids2[k]
                        partial.append((len(different)+l,len(different)+u,tag))
                    different+=line
                new=edit_result(r,different,partial,'mutation')
            elif action=='extension':
                ix=rng.randrange(len(parts))
                if not parts[ix].endswith('.'):continue
                phrase=rng.choice(EXTENSIONS)
                modified_parts=parts[:]
                modified_parts[ix]=modified_parts[ix][:-1]+', '+phrase+'.'
                different=' '.join(modified_parts)
                start=different.index(phrase)
                new=edit_result(r,different,[(start,start+len(phrase)-1,'unsupported_addition')],action)
            else:
                if action=='related':
                    sentence=donor(i,Bag(plain(doc),cache),Bag(plain(a),cache),group)
                    if sentence is None:continue
                else:
                    sentence=rng.choice(OPINIONS)
                at=rng.randint(1 if action=='opinion'else 0,len(parts))
                more=[(s,False)for s in parts]
                more.insert(at,(sentence,True))
                if len(parts)>1 and rng.random()<.42:
                    other=rng.choice([x for x in OPINIONS if x!=sentence])
                    more.insert(rng.randint(1,len(more)),(other,True))
                different=''
                for t,bad in more:
                    if different:different+=' '
                    if bad:partial.append((len(different),len(different)+len(t)-1,'unsupported_addition'))
                    different+=t
                new=edit_result(r,different,partial,action)
            if new:break
        if new:
            rows_out.append(new)
            rows_out.append(edit_result(r,' '.join(parts),[],'base'))
        if len(rows_out)>=6400:break
    return rows_out

def main():
    rng=random.Random(SEED)
    deny=protections()
    authored=list(stories())
    assert len(authored)==144
    source=get('auxiliary')
    reserve=get('challenge')
    for x in authored:
        assert not (deny & (document_keys(x)|{signature(x['model_output']),signature(x['document_text'])}))
    for x in authored:
        deny.update(document_keys(x))
        deny.add(signature(x['document_text']))
    print('source check',len(source),flush=True)
    rows=build(source,rng)
    for r in reserve:
        deny.update(document_keys(r));deny.add(signature(r['document_text']));deny.add(signature(r['model_output']))
    assert all(not (deny & (document_keys(r)|{signature(r['model_output']),signature(r['document_text'])}))for r in rows)
    rng.shuffle(rows)
    chosen=defaultdict(list)
    for r in rows:
        key=r['domain'],r['mechanism']
        quota=dict(base=48,mutation=29,related=15,extension=9,opinion=9)[r['mechanism']]
        if len(chosen[key])<quota and len(r['document_text'])<12000 and len(r['model_output'])<1000:
            chosen[key].append(r)
    subset=[r for k in sorted(chosen)for r in chosen[k]]
    meta=dict(seed=SEED,recipe=checksum(__file__),scenarios=checksum('tools/scenarios38.py'),
        source='derived from sources.json / auxiliary only. CC BY 4.0. New edits by this project.',
        labels='exact offsets of generated edits followed by C1. Natural base labels weak. Related donors may accidentally be supported.',
        mixtures=Counter(r['mechanism']for r in rows),changes=Counter(s['type']for r in rows for s in r['spans']),
        validation='authored, twelve original documents. 144 correlated variants. Kept out of training.',
        subset='paraphrase is a subset of mixture, not an independent validation',outputs={})
    for k,data in [('authored',authored),('mixture',rows),('paraphrase',subset)]:
        entry=meta['outputs'][k]=pack(k,data)
        print(k,len(data),entry['positives'],entry['spans'],entry['bytes'],flush=True)
    print(meta['mixtures'],meta['changes'],flush=True)
    write_obj(D/'synthetic.json',meta)

if __name__=='__main__':main()
