from start65 import *
from fix.logic65 import *
from spanver.module import lexical_session
assert sha(U/'fix/registration.json')=='25fbc53f60f3090cc938f2c039a19e2dbe516ace57969cf674843d5288028ad3'
for x,y in [('0','0'),('01','1'),('00100','100'),('100.00','100'),('0,5070','0.507'),('00,00','0'),('012.30100','12.301'),('010','10')]:
    assert decimal(x)==y
assert corrected('сто')==corrected('0100.0')=={'100'}
assert corrected('0,50')==corrected('0.5')=={'0.5'}
assert rule43b.numbers('1 10 100')=={'1'} and corrected('1 10 100')=={'1','10','100'}
def point(a,b):return dict(start=a,end=b,risk=.75,type='unsupported_addition',confidence=.8)
def suite():
    a='Сумма равна 100 рублям.'
    d='Сумма равна 10 рублям.'
    assert not transform([],a,d,0) and transform([],a,d,1)
    assert not transform([],a,'Сумма равна 100.0 рублям.',1)
    # Synthetic support values are used only to test the branch conditions in isolation.
    class Scores:
        def __init__(self,answer):self.answer=answer
        def wu(self,s):return .52 if s==self.answer else (0. if s.startswith('Перв') else .94)
    small='Да. Первый новый длинный отрывок.'
    raw=[point(0,1)]
    assert not transform(raw,small,'строка источника',0,score=Scores(small))
    assert transform(raw,small,'строка источника',2,score=Scores(small))==raw
    assert not transform([point(7,11)],small,'строка источника',2,score=Scores(small))
    two='Короткие новости редакции. Дополнительная фраза репортёра.'
    raw=[point(0,6)]
    assert len(transform(raw,two,'источник',0,score=Scores(two)))==1
    assert len(transform(raw,two,'источник',4,score=Scores(two)))==2
    equal=0
    for a,d,raw in [(small,'Рассказ об огороде.',[point(0,1)]),(two,'Источник печатает новости редакции.',[point(4,11)]),
             ('Описание ремонта.','Описание ремонта.',[]),('Число 500 утвердили','Число 50 утвердили',[]),
             ('Тест','Тест',[point(0,2)]),(two,two,[point(0,6),point(8,11)]),('','',[])]:
        assert transform(raw,a,d)==rule53.transform(raw,a,d)
        equal+=1
    for mask in range(8):
        assert transform([],'Осина растёт у забора.','Сад у дома.',mask)==[]
    return equal
if __name__=='__main__':
    with lexical_session():n=suite()
    print('Unit checks',n,'original comparisons. Digits, missing score and vacant quota OK.')
