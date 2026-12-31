"""Full enumerator equivalence on invented cases only. No evaluation or training input."""
from assess65 import *
from support import tight65 as rule
from fix.logic65 import transform
def span(l,r,risk=.61):
    return dict(start=l,end=r,type='unsupported_addition',risk=risk,confidence=.7)
def test():
    variants=rule.menu()
    assert len(variants)==len(set(variants))==12096 and variants[0]==rule.BASE
    a='Ольга привезла в посёлок 100 саженцев. Семена липы проданы покупателю. Двери сарая открыты.'
    d='Ольга привезла в посёлок 10 саженцев. Двери сарая открыты. В саду начались весенние работы.'
    cases=[(a,d,[]),(a,d,[span(0,len(a)-1)]),(a,d,[span(0,14),span(60,68)]),
           ('Да. '+a,d,[span(0,1)]),(a,a,[span(0,12)]),(a,'Февраль выдался морозным.',[span(7,30)])]
    checks=0
    with lexical_session():
        for text,doc,raw in cases:
            def measure(x):
                return [int(digest(independent.tos(x))[j:j+5],16) for j in range(0,50,2)]
            assert transform(raw,text,doc,0)==rule53.transform(raw,text,doc)
            values=rule.grid(raw,text,doc,measure)
            assert values.shape==(12096,25)
            state=rule.Support(text,doc)
            for p,row in zip(variants,values,strict=True):
                actual=rule.transform(raw,text,doc,p,state=state)
                assert row.tolist()==measure(actual),p
                checks+=1
    return checks
if __name__=='__main__':print('Invented full grid checks',test())
