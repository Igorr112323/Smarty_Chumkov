"""Additional synthetic controls for the isolated, shared E2 subset."""
import sys,inspect
def table_check(entry,actual):
    old=entry._lib_scope
    new=actual._bindings64()[0]._lib_scope
    assert new is not old
    months=set(old._ABBR)
    units=set()
    for word in old._MONTHS:
        months.update(word+end for end in ('','я','ь','а','е','ю','ем','ом'))
    for word,abbr,_,_ in old._UNITS:
        units.add(abbr)
        units.update(word+end for end in ('','ь','ы','а','ов','ок','я','е','у','ах','ам','ами','ой','и','ек','ей','ом','ях','ем','ю','у','ка','ки'))
    inside=inspect.getclosurevars(old.unit).nonlocals['_unit_table']
    dates=inspect.getclosurevars(old.month).nonlocals['_month_table']
    assert set(inside)==units and set(dates)==months
    assert all(new.unit(k)==old.unit(k)==v for k,v in inside.items())
    assert all(new.month(k)==old.month(k)==v for k,v in dates.items())
    tests={value+tail for value in units|months for tail in ('!', 'ж', '00', '🧰')}
    tests.update(('', '1','𝟚','🚛','кофе','апрель.','м.','СМ','Г','июнь\n'))
    for word in tests:
        assert new.month(word)==old.month(word)
        assert new.unit(word)==old.unit(word)
    return dict(units=len(units),months=len(months),negative=len(tests))

def independence(actual,xm,sem,reference,model,raw):
    data=[]
    for length in (95,96,97,191,192,193,1535,1536,1537):
        # Long repeated words and numerous short tokens exercise different _Unknown guards.
        for sentence in ('ж'*length,('я '*(length//2+1))[:length-1]+'я'):
            assert len(sentence)==length
            data.extend(((sentence,sentence),(sentence,'Заказ на 7 комплектов. '+sentence),
              ('Заказ на 4 комплекта.',sentence+' Заказ на 8 комплектов.')))
    for tag in ('## A-12\n','## 13\n','## ١٣\r\n',' \t## ab-123  \r\n','## 𝟙𝟛\n','## A-42 — часть строки\n','## 79'):
        clause='Полку закрепили тремя болтами.'
        change='Полку закрепили четырьмя болтами.'
        for doc in (tag+clause,clause+'\n'+tag+change,tag+tag+change):
            data.extend(((clause,doc),(change,doc),(tag+clause,doc)))
    for x,y in (('790','790'),('32','34'),('𝟠','𝟡'),('1,240','1.240'),('0002','02'),('−5','5'),('25%','25'),('21-07-2045','2045-07-21')):
        a='Произвели '+x+' деталей.'
        d='Произвели '+y+' деталей.'
        for pa,pd in ((a,d),(a+' '+d,d+' '+a),(a+' '+a, d+' '+d),('Что дальше? '+a,d),
                      ('- '+a,d+'!'),('12. '+a,d),('• '+a,d),('## 5\n'+a,'## X-10\n'+d)):
            data.append((pa,pd))
    data+=[('Участок закрыт?','Участок закрыт?'),('## 78','Объект неизвестен.'),
           ('?','?'),('??? ; ;;','???;'),('Узел 5. Узел 8.','Узел 4. Узел 6.'),
           ('Расход составил 4 литра. '+'я'*97,'Расход составил 5 литров.'),
           ('На согласование подали 8 заявок.','На согласование подали 8 заявок. '+'с'*98)]
    counts={'add':0,'clear':0,'keep':0}
    token_count=0
    changed=0
    for a,d in data:
        clean=xm.clean_document(d)
        assert actual.clean_document(d)==clean
        changed+=int(clean!=d)
        expected=sem.inspect64(clean,a)
        assert actual.inspect64(clean,a)==expected
        counts[expected[0]]+=1
        original=reference.infer64(d,a,raw)
        regions,events,vectors=actual.infer_channels64(d,a,model)
        assert regions==original and not events
        compare=[]
        for pair,ev in xm.prep64(d,a)[0]:
            compare.extend(xm.cost.inputs(a,*pair,ev,raw)[1])
        assert tuple(compare)==tuple(vectors)
        token_count+=len(vectors)
    assert all(counts.values()) and changed>0
    return dict(cases=len(data),operations=counts,changed=changed,tokens=token_count)
