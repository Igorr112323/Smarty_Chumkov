"""Offline synthetic equivalence for plan 16. No benchmark or corpus access."""
from pathlib import Path
import sys,inspect,hashlib,ast,json

def hre(data):return hashlib.sha256(data).hexdigest()
def verify_sre(base):
    meta=json.loads((base.parent.parent/'standard/receipt.json').read_bytes())
    remaining=meta['link'].get('sre_uint32')
    if not remaining:return {}
    lines=(base/'spanver/product.py').read_text(encoding='utf8').split('\n')
    checked={}
    for k,detail in remaining.items():
        prefix='        table=' if k=='runtime' else '    CONSTANTS='
        line,=[s for s in lines if s.startswith(prefix)]
        assert hre(line.encode('utf8'))==detail['literal_sha']
        rows=ast.literal_eval(line[len(prefix):])
        assert len(rows)==detail['rows']
        hashes=[]
        def recover(raw):
            assert type(raw) is bytes and len(raw)%4==0
            hashes.append(hre(raw))
            ints=list(memoryview(raw).cast('I'))
            import struct
            assert struct.pack('<%dI'%len(ints),*ints)==raw
            return ints
        if k=='runtime':
            expanded=[(p,f,f2,recover(seq),g,names,look) for p,f,f2,seq,g,names,look in rows]
        else:
            expanded=[(expected,(p,f,recover(seq),g,names,look)) for expected,(p,f,seq,g,names,look) in rows]
        assert hashes==detail['sha256_uint32le']
        encoded=json.dumps(expanded,sort_keys=True,ensure_ascii=False,separators=(',',':'),allow_nan=False).encode('utf8')
        assert hre(encoded)==detail['table_sha'] or hre(encoded+b'\n')==detail['table_sha']
        checked[k]=len(rows)
    return checked

def guarded(actual,original):
    top=inspect.getclosurevars(actual.inspect64).nonlocals
    aux=inspect.getclosurevars(top['_evaluate']).nonlocals
    if '_safe64' not in aux:return {}
    safe=aux['_safe64']
    samples=[
        'Груз передан.',
        'Цех №5 принял заказ.',
        'Деталь поступила вчера?',
        'До проведения испытаний.',
        'Сроки назначены от 12 до 19 часов.',
        'Длина 12 см.',
        'Заявки от 15 кг до 19 часов.',
        'Если выполнено условие.',
        'Только если проведена проверка.',
        'Предъявите допуск, если заказ принят.',
        'Период с 99.78.2019 согласован.',
        'Заказчик не имеет возможности подтвердить факт.',
        'Предоставить семьдесят восемь деталей.',
        'При наличии доступа и при наличии заявки.',
        'По причине недоступности участка.',
        'Одна тысяча и сто семь карточек.',
        'Размер 9,32 метра.',
        'Размер 10.65519 метра.',
        'Масса 0.3 кг.',
        'Упомянут год ၂၀၂၁.',
        'Кабель 𝟚𝟠 м проведён.',
        'Груз принят в количестве ٤ единиц.',
        'Выплачено 7 888 рублей.',
        'Первый этап предшествовал проверке.',
        'Еще один ответ с пропуском.',
        'Измерения с 3 до 2 часов.',
        'Отчёт '+('1'*24)+' подписан.',
        'Отчёт '+('9'*25)+' подписан.',
        'Расход '+('1'*90)+' кг.',
        'Ответ '+('с'*100)+'.',
        'Проверка '+('выполнена '*195)+'.']
    first='Установили 8 светильников и 2 щита на объекте. '
    second='Установили 7 светильников и 2 щита на объекте. '
    total=skipped=guarded=exceptions=oversize=0
    for t in samples:
        try:row=original._wordlist(t)
        except original._Unknown:oversize+=1
        else:
            assert row==aux['_wordlist'](t)
            allow=safe(row[1])
            if allow:skipped+=1
            else:guarded+=1
            try:result=original._parse(row,{})
            except original._Unknown:
                exceptions+=1
                assert not allow
            else:assert result==aux['_parse'](row,{})
        for a,d in ((t,second),(first+t,second),(t+' '+first,second),(first,second+t)):
            assert actual.inspect64(d,a)==original.inspect64(d,a)
            total+=1
    assert min(skipped,guarded,exceptions,oversize)>0
    return dict(checked=total,eligible=skipped,deliberate_parse=guarded,unknown=exceptions,oversize=oversize)

def projected(actual,original,model,source,predict,events=()):
    ent,statements,_=actual._bindings64()
    if not hasattr(statements,'resolve64'):return {}
    document='Монтажник заменил 4 лампы. Бригада проверила 6 щитов. На стенде была схема.'
    prefix='Монтажник заменил 24 лампы.'
    examples=[
        (prefix,document),
        (prefix+' Бригада проверила 6 щитов.',document),
        ('Бригада проверила 6 щитов. '+prefix,document),
        (prefix+' На причале плыл парусник.',document),
        ('На причале плыл парусник. '+prefix,document),
        (prefix+' Лампы заменили? На стенде была схема.',document),
        ('Монтажник заменил 004 лампы.',document),
        ('В отчёте на складе оказалось от 7 до 8 приборов.',document),
        ('На полке с 12 до 5 деталей.',document),
        ('Монтажник заменил 34,51 лампы.',document),
        ('При наличии заявки заменены 7 деталей.',document),
        ('Монтажник заменил 9 ламп, если выполнены условия.',document),
        ('Заменены 8 ламп. Если не прошло 7 дней.',document),
        ('Нет подтверждения, но монтажник заменил 8 ламп.',document),
        ('  '+prefix+'  \r\n',document),
        ('   ✈   ','📄'),
        ('Кто проверял 16 щитов?',document),
        ('Бригада проверила 65 щита.',document),
        ('Бригада проверила 634591 щита.',document),
        ('Бригада проверила 66 щит.',document),
        (document,document),
        ('Схема на стенде находилась.',document)]
    for count in (255,256,257):
        a=prefix+' '+' '.join('опора' for _ in range(count-len(prefix.split())))
        assert len(a.split())==count
        examples.append((a,document))
    sample=examples+list(events)
    direct=known=restored=mixed=strong=rules=multi=0
    for a,d in sample:
        clean=original.clean_document(d)
        raw=original.proof.statements(a,clean)
        assert raw==statements(a,clean)
        if len(a.split())<=256:
            result,full=statements.resolve64(a,clean)
            if result is None:
                assert full==raw
                restored+=1
                mixed+=int(any(tag and tag!='=' and grade>=2 for l,r,tag,grade in raw))
            else:
                direct+=1
                assert full is None
                assert raw and all(tag and (tag=='=' or grade>=2) for l,r,tag,grade in raw)
                expected=tuple((l,r) for l,r,tag,grade in raw if tag!='=')
                assert result==expected
                known+=int(not result)
                strong+=len(result)
        else:multi+=1
        reference=predict(d,a,source)
        assert reference==actual.infer64(d,a,model)
        details,op=actual.decision64(d,a,model)
        if isinstance(details,dict):
            assert len(a.split())<=256
            rules+=1
            assert actual.sem_apply(details['resolved'],op)==reference
        assert ent._seg_request.get() is None
    assert direct and known and restored and mixed and strong and rules and multi
    return dict(cases=len(sample),projectable=direct,all_clean=known,strong=strong,full_restoration=restored,
        mixed_details=mixed,applied=rules,multiblock=multi)
