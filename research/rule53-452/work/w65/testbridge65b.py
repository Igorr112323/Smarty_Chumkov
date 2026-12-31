"""Standalone structural and full-menu tests, no corpus access."""
from assess65 import stable
from bridge import frame65 as F,gate65b as G
import numpy as np
def check(a,d,want,kind=None,spans=None):
    raw=[] if spans is None else spans
    guard=F.distinct(raw,a,d)
    if want is None:assert guard is None
    else:
        assert guard is not None
        stable(guard,a)
        assert [a[s['start']:s['end']+1] for s in guard]==want
        if kind:assert [s['type'] for s in guard]==kind
        assert G.restore(raw,a,d,G.DEFAULT)==guard
cases=[
 ('Код рейса 64','Код рейса 643.',['64'],['number']),
 ('Масса равна 1,5 кг.','Масса равна 1.50 кг.',[]),
 ('Общее число равно 10.','Общее число равно 1.',['10'],['number']),
 ('Всего известно два проекта.','Всего известно два проекта.',[]),
 ('Пункт выдачи закрыт.','Пункт выдачи открыт.',['закрыт'],['contradiction']),
 ('Отдел Томска не работает.','Отдел Томска работает.',['не']),
 ('Отдел Томска работает.','Отдел Томска не работает.',['работает']),
 ('В мае школа открыта.','В ноябре школа открыта.',['мае'],['temporal']),
 ('Запрос направили Ивану.','Запрос направили Виктору.',['Ивану'],['entity']),
 ('Проект весит 10 г.','Проект весит 10 кг.',['г'],['number']),
 ('Узел 77 открыт. Стенд стоит справа.','Узел 75 открыт. Стенд стоит справа.',['77']),
 ('Тест 100 для Игоря.','Тест 101 для Игоря. Тест 100 для Ивана.',None),
 ('Тест 100 для Игоря.','Тест 101 для Ивана.',None),
 ('русская Ёлка   🌱','Русская елка 🌱',[]),
 ('Описан порядок эксперимента.','Утром все допуски подписаны.',None),
 ('Проба 5 дала 3 ошибочных результата.','Проба 5 дала 4 ошибочных результата.',['3'])]
for case in cases:check(*case)
def full_test(a,d,raw):
    from assess65 import rule53
    st=G.Bridge(raw,a,d)
    assert st.output(G.BASE)==rule53.transform(raw,a,d)
    def encode(pred):
        result=[len(pred)]
        for x in pred:
            result.extend((x['start'],x['end'],round(1000000*x['risk']),round(1000000*x['confidence']),
                     ['entity','scope','temporal','unsupported_addition','number','contradiction'].index(x['type'])))
        assert len(result)<=25
        return result+[0]*(25-len(result))
    menu=G.menu()
    assert len(menu)==4130 and menu.count(G.DEFAULT)==2
    pre=G.grid(raw,a,d,encode)
    assert pre.shape==(4130,25)
    for idx,p in enumerate(menu):
        val=st.output(p);stable(val,a)
        assert encode(val)==pre[idx].tolist()
        if idx%83==0 or idx in (1,2,4129):assert val==G.restore(raw,a,d,p)
for a,d in [
    ('Описан порядок эксперимента.','Утром все допуски подписаны.'),
    ('В отчёте сумма 35. Позже рассказали про новый офис.','Проверены только суммы 5 и 20.'),
    ('Офис работает утром. В отчёте не содержится данных.','Пока детали не публиковали.'),
    ('Офис работает утром. Лицензия у Севера. Ожидалось продолжение работ.','Офис работает утром. Вопросы об оплате решают отдельно.'),
    ('Стол стоит у стены. Цена заказа 12 рублей.','Стол стоит у стены. Товары поступают каждый день.'),
    ('Код рейса 64','Код рейса 643.')]:
    for raw in [[],[F.ev.span(0,9,.38,'entity')],[F.ev.span(0,len(a)-1,.56,'scope')]]:
        full_test(a,d,raw)
print('Synthetic only.',len(cases),'cases,',18*4130,'menu comparisons passed')
