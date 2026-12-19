"""Explicit development checks. These examples are separate from OOF and the synthetic training set."""
from spanver.pivot_fact import detect
from spanver.pivot_rescue import fact_slot
from spanver.pivot_features import extract
from spanver.protocol_candidates import candidate_spans
from tools.pivot_prepare import OUT,dump
import gzip,json
def cases():
    examples=[
        ('В 2020 году мост длиной 720 метров открыт для пешеходов. У моста две опоры.',
         'Мост открыли для пешеходов в 2020 году.','Его высота составила 840 метров.'),
        ('Туннель под проспектом открыли в октябре. Внутри две полосы движения.',
         'Туннель под проспектом открыли в октябре.','Его ширина составляет 16 метров.'),
        ('Книгу напечатали в местной типографии. Редактор получил премию.',
         'Книгу напечатали в местной типографии.','Тираж составил 1500 экземпляров.'),
        ('В горной долине находится солёное озеро. Вода в озере прозрачная.',
         'В горной долине находится солёное озеро.','Глубина озера составляет 18 метров.'),
        ('Компания арендует офис в центре города. Рядом расположен городской парк.',
         'Компания арендует офис в центре города.','Площадь офиса составляет 245 квадратных метров.'),
        ('Новая библиотека открылась в посёлке весной. Здесь проходят встречи с писателями.',
         'Новая библиотека открылась в посёлке весной.','Вместимость зала составляет 110 мест.'),
        ('Робота впервые показали на выставке в Омске. Прототип получил приз.',
         'Робота впервые показали на выставке в Омске.','Масса робота составляет 53 килограмма.'),
        ('Семья купила небольшую ферму возле леса. На ферме пасутся овцы.',
         'Семья купила небольшую ферму возле леса.','Стоимость фермы составляет 850000 рублей.')]
    for d,lead,adding in examples:
        answer=lead+' '+adding
        yield d,answer,[(len(lead)+1,len(answer)-1)]
        yield d+' '+adding,answer,[]
        yield d,lead+' '+adding[:-1]+'?',[]
        yield d,lead+' Например, '+adding[0].lower()+adding[1:],[]
def main():
    with gzip.open('tools/pivot_lm.json.gz','rt',encoding='utf8') as f:lm=json.load(f)
    reports={}
    for kind in ('initial','revised'):
        counts=[0,0,0,0];fail=[]
        for i,(doc,ans,truth) in enumerate(cases()):
            if kind=='initial':
                raw=extract(ans,doc,[(.5,.5,.5) for _ in candidate_spans(ans)],lm)
                result=fact_slot(raw[1]) or []
            else:
                result=detect(ans,doc) or []
            if i==0:print(kind,result)
            if result!=truth:fail.append(i)
            counts[0]+=int(bool(result) and result==truth)
            counts[1]+=int(bool(result) and result!=truth)
            counts[2]+=int(bool(truth) and result!=truth)
            counts[3]+=int(not truth and not result)
        reports[kind]=dict(counts=counts,failures=fail)
    dump(OUT/'22-probes.json',reports);print(reports)
if __name__=='__main__':main()
