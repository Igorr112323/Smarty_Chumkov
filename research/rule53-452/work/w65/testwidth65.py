"""Before data. All gate configurations, generated parameters and made-up input only."""
from assess65 import stable,rule53
import numpy as np
from width import widen65 as t
def encode(vals):
    result=[len(vals)]
    for h in vals:result.extend([h['start'],h['end'],round(h['risk']*1000000),round(h['confidence']*1000000),
                         ('number','temporal','contradiction','entity','scope','omission','unsupported_addition').index(h['type'])])
    return result+[0]*(25-len(result))
def synthetic_fast(a,d,n):
    whole,units=t.dual.evidence(a,d)
    nlocal=len(units[0][-1]) if units else len(t.ev._FAST_PARAMS[-1])
    return [(v,)+(0.,)*(len(whole)-1) for v in (n,n-1.5,n-1)]+[(n-.5,)+(0.,)*(nlocal-1)]
def run():
    items=t.menu()
    assert len(items)==len(set(items))==5672
    n=0;k=0;stops=0;effects=set()
    for a,d in [
      ('Эта выставка длится неделю. Вход для гостей бесплатный.','Для гостей проведут обзорную экскурсию.'),
      ('Запись для посетителей временно прекращена.','Запись для посетителей временно открыта.'),
      ('Срок выполнения 2026.','Срок выполнения 2022.'),
      ('Города и достопримечательности. Новый музей откроют в мае.','Города и достопримечательности. Новых планов нет.'),
      ('Ответ содержит цифру 14. Следом указана стоимость приёма.','В июле вход на объект запрещён.'),
      ('Проверена стоимость работ.','В документе не говорится о требованиях.'),
      ('Глава журнала. Еще текст. '*150,'В библиотеке праздник.'),
      ('Дата и время.','Вчера.'*170)]:
        for score in (-3.,-.2,2.):
            fast=synthetic_fast(a,d,score)
            for raw in ([],[t.ev.span(0,len(a)-1,.48,'unsupported_addition')]):
                st=t.dual.Paired(raw,a,d,fast)
                if st.stop:stops+=1
                results=t.grid(raw,a,d,encode,fast=fast)
                assert results.shape==(5672,25)
                assert t.output(st,t.BASE)==rule53.transform(raw,a,d)
                for i,x in enumerate(items):
                    vals=stable(t.output(st,x),a)
                    assert results[i].tolist()==encode(vals)
                    if i in (0,1,2,len(items)-1,433):assert vals==t.restore(raw,a,d,x,fast=fast)
                    if not st.stop:effects.add((bool(st.pred),bool(vals)))
                    k+=1
                n+=1
    print('Cases',n,'checks',k,'stops',stops,'effects',sorted(effects))
    assert len(effects)==4 and stops>0 and k==5672*48
if __name__=='__main__':run()
