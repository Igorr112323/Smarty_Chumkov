"""Balanced counterfactuals: answers are identical in a pair, only their evidence changes."""
from tools.pivot_prepare import store,dump,OUT
from spanver.pivot_features import profile,context
from collections import Counter
import json,gzip,hashlib
def dataset():
    categories=[
      ('Маяк','появился на берегу пролива','Высота башни составляет','метров','Расстояние до причала составляет','Проект подготовил'),
      ('Завод','начал выпуск оборудования','Площадь цеха составляет','квадратных метров','Площадь склада составляет','Проект подготовил'),
      ('Ледокол','приступил к зимней навигации','Длина судна составляет','метров','Радиус разворота составляет','Испытания проводил'),
      ('Заповедник','вошёл в сеть охраняемых территорий','Площадь заповедника составляет','гектаров','Площадь озера составляет','Экспедицию возглавлял'),
      ('Поезд','вышел на регулярный маршрут','Скорость поезда составляет','километров в час','Скорость встречного поезда составляет','Первый рейс выполнил'),
      ('Планетарий','принял первых посетителей','Вместимость зала составляет','мест','Вместимость соседнего кинотеатра составляет','Реконструкцию проводил'),
      ('Журнал','перешёл на цветную печать','Тираж выпуска составляет','экземпляров','Тираж приложения составляет','Номер редактировал'),
      ('Питомник','начал работу в долине','Площадь участка составляет','гектаров','Площадь соседнего поля составляет','Открытие проводил')]
    names='Прибой Орион Сапфир Амур Эридан Сатурн Огонёк Рассвет Кристалл Восход Гамма Озеро Малахит Бриз Каскад Волна'.split()
    people='Самарин Климов Озеров Северов Майоров Белов Сумин Крайнов Алёшин Воронов Громов'.split()
    for j,(noun,event,key,unit,foil,role) in enumerate(categories):
        for m,name in enumerate(names):
            prefix=f'{noun} «{name}» {event} в {1980+(j*7+m*3)%44} году.'
            main=35+10*((m+j)%5)+(m%5)
            other=main+10
            if j in (1,6):main*=100;other*=100
            person=people[(m+j)%len(people)]
            statement=f'{key} {main} {unit}.'
            attribution=f'{role} {person}.'
            distractor=f'{foil} {main} {unit}.'
            normal=f'{foil} {other} {unit}.'
            for category,assertion,ok,wrong in [
                ('addition',statement,statement+' '+normal,normal),
                ('binding',statement,statement+' '+distractor,distractor),
                ('change',statement,statement,statement.replace(str(main),str(other))),
                ('entity',attribution,attribution+' '+normal,normal+' В совещании участвовал Семёнов.')]:
                lead=prefix+' ' if (m+j)%2==0 else ''
                tail='' if lead else ' '+prefix
                a=lead+assertion+tail
                for flagged,info in [(False,ok),(True,wrong)]:
                    d=prefix+' '+info
                    l=len(lead);h=l+len(assertion)-1
                    assert a[l:h+1]==assertion and (assertion in d)!=flagged and prefix in d
                    yield dict(document_text=d,model_output=a,group=category,split='train',
                        spans=[dict(text=assertion,start=l,end=h,type='unsupported_addition' if category!='change' else 'contradiction')] if flagged else [],
                        focus=[l,h])
def main():
    raw=list(dataset())
    with gzip.open('tools/pivot_lm.json.gz','rt',encoding='utf8') as f:
        lm=json.load(f)
    seen=set();pools=[];examples=[];stats=Counter()
    for j in range(0,len(raw),2):
        pos,neg=raw[j:j+2]
        keys=[(r['document_text'],r['model_output']) for r in (pos,neg)]
        assert len(set(keys))==2 and keys[0][1]==keys[1][1]
        if any(key in seen for key in keys):
            stats['repeated']+=2;continue
        seen.update(keys)
        for r in (pos,neg):
            l,h=r['focus']
            q=r['model_output'][l:h+1]
            x=profile(q,context(r['document_text']),lm)
            pools.append([x,int(bool(r['spans'])),r['group']])
            examples.append(r)
            stats[r['group']]+=1
    store('hard',pools);store('examples',examples)
    digest=hashlib.sha256(json.dumps(examples,sort_keys=True,ensure_ascii=False).encode()).hexdigest()
    desc=dict(generated=len(raw),kept=len(examples),errors=sum(t[1] for t in pools),hist=stats,sha256=digest)
    dump(OUT/'22-hard.json',desc)
    print(desc)
if __name__=='__main__':main()
