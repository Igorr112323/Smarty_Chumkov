def extra_logic(actual,original,model,source,mode):
    import inspect
    ent,statements,agree=actual._bindings64()
    cls=inspect.getclosurevars(statements).nonlocals['Context']
    guards=0
    labels=0
    counts=0
    total=0
    checked=0
    events=[]
    for n in (1,2,7,8,9,16,33):
        terms=['Мастер отремонтировал %d шкафов в цехе №%d.'%(90+k,k+1) for k in range(n)]
        d=' '.join(terms)
        a=' '.join(reversed(terms))
        novel='Мастер отремонтировал 72 шкафа в цехе №29.'
        events.extend([(a,d),(novel,d),(novel,d+' '+novel),
             (' '.join(terms[:n//2]+[novel]+terms[n//2+1:]),d)])
    for sample in (
        'Машины перевезли {} кг топлива.',
        'На полке №{} лежало {} принадлежностей.',
        'Участок прошли за {} часов.',
        'Деталь в ящике {}.',
        'Подъезд {} закрыли, если не предъявлен пропуск.',
        'Поставщик не принял {} деталей.',
        'Закрытие {} отделов привело к сокращению рабочих мест.',
        'Олег передал Марине {} расписок.',
        'Марине переданы Олегом {} расписок.',
        'Провели {} проверок в течение {} минут.',
        'Масса {} кг, высота {} м.',
        'Текст №{} подлежит проверке.',
        'Согласно источнику {} вероятность составила {} процента.',
        'Время {}:35 осталось.',
        'Срок до {}.09.2010.',
        'Из #{}, артикул А{} готов.',
        'Комплект №{}в.',
        'Кабель {} 120 см закуплен.',
        'Один отсек и {} корзин.',
        'Объём {} тысяч тонн.',
        'Площадь увеличилась на {} метров.',
        'Сроками назначены {} мая и {} июня.',
        'На улице Ёлочная у дома {} выросли {} ёлок.',
        'В городе Санкт-Петербург прошло {} лет.',
        'Изменение положения в РФ затронуло {} человек.',
        'Общий сбор {} рублей!',
        'Оплачено {} млн рублей.',
        'Показатель {}.5 см.',
        'Отчёт № {} № {} подписан.',
        '№{} №{} из {}.',
        'На складе 🚛 принято {} ящиков.',
        'Сумма {} %.',
        'Документ №{} содержит номер {}.',
        'Объём {} 555 343 кубометров',
        'Отказ невозможно дать без {} подписей.',
        'Нет сведений о {} событиях.',
        'Заказ №{} поступил?',
    ):
        xs=['0','0002','77','016','77138','423456789012345678','1234567890123456789','𝟙𝟜']
        lines=[sample.format(x,xs[(j+1)%len(xs)],xs[(j+2)%len(xs)]) for j,x in enumerate(xs)]
        events.append((' '.join(lines[1::2]),' '.join(lines[::2])))
        events.append((' '.join(lines[::2]),' '.join(lines)))
    events.extend([
      ('Лампы меняют при наличии 2 заявок.','В случае ремонта при наличии 2 заявок заменят лампы.'),
      ('Часы №42 перенастроены.','Часы №41 перенастроены. Часы №42 перенастроены вчера.'),
      ('Номер 6 указан.','Указан номер 7. Указан номер 8. В документе 6 указан номер 6.'),
      ('Игорь не вернул 3 экземпляра.','Игорь вернул 5 экземпляров. Игорь не вернул 03 экземпляра.'),
      ('Борис передал Игорю 3 документа.','Игорь передал Борису 2 документа. Борис передал Игорю 3 договора.'),
      ('У двери 8 собрались 3 посетителя.','У двери 3 собрались 8 посетителей. У двери 8 собрались 3 посетителя вчера.')
    ])
    for a,d in events:
        ref=original.proof.Context(d)
        alt=cls(d)
        for k in ('words','nums','by','docs','raw','literals'):
            assert getattr(ref,k)==getattr(alt,k),(k,checked)
        if hasattr(alt,'patterns'):
            guards+=sum(bool(v) for v in alt.patterns.values())
        for piece in alt.raw:
            assert alt.flags64(piece)==original.proof.flags(piece)
            assert alt.match(piece,False)==ref.match(piece,False)
            labels+=1
        for l,r in ent._lib_scope.regions(a):
            assert alt.flags64(a[l:r+1])==original.proof.flags(a[l:r+1])
            for previous in (False,True):
                assert alt.match(a[l:r+1],previous)==ref.match(a[l:r+1],previous)
                counts+=1
        assert statements(a,d)==original.proof.statements(a,d)
        assert actual.infer64(d,a,model)==original.infer64(d,a,source)
        assert ent._seg_request.get() is None
        assert ent._shape_cache.get() is None
        checked+=1
        total+=len(alt.docs)
    if mode in ('U1','U2','U3'):assert guards>0
    return dict(cases=checked,contexts=total,literal_matches=labels,comparisons=counts,forms=guards)


def headers():
    mini='Панель №35 прошла проверку.'
    short=[
        (mini,'## XT-481\nПанель №23 прошла проверку.'),
        (mini,'## ZX-76\r\nПанель №35 прошла проверку.'),
        ('Фонтан включили в 16 часов.','  ## q-7  \r\nФонтан включили в 15 часов.'),
        ('Номер рейса 143.','## 92\n## Mu-32\nНомер рейса 134.'),
        ('Число станков 19.','## Z-1\n'),
        ('Осмотр 29 закрыт.','## ١٤\nОсмотр 23 закрыт.'),
        ('Поступило 16 деталей.','## XY-20 — пометка\nПоступило 17 деталей.'),
        ('Игорь подписал письмо.','## Q-007\nИгорь не подписал письмо.'),
        ('Нарушений не выявлено.','## YZ-65\nПроверены документы.\n## U-7\nНарушений не выявлено.'),
        ('Вход разрешён.','## X-1\n'+'Вход запрещён. '.ljust(65536-len('## X-1\n')))]
    long=[
        ('Рейс №8 согласован.',('## X-8\n'+'Рейс №9 согласован. '*4000)[:65537]),
        (('Рейс 8 согласован. '*250)[:4097],'## X-8\nРейс №9 согласован.')]
    assert len(short[-1][1])==65536 and len(long[0][1])==65537 and len(long[1][0])==4097
    return short,long

def histogram(actual,original,model):
    expectations=decision=intervals=0
    for size in (1,2,3,6,11,12,13,23,35):
        bounds=[(j,j+1,3*j+5,3*j+6,False) for j in range(size)]
        m=(0.,False,False,(),(),())
        events=[]
        local=tuple(((j+1)%7)/7. for j in range(size))
        loc=tuple(((j+2)%8)/8. for j in range(size))
        state=(bounds,m,(),local,(loc,),events,(),())
        smaller=(bounds,m,local,loc,events)
        width=bounds[-1][3]+1-bounds[0][2]
        on=((bounds[0][2],bounds[0][3]),)
        whole=original._whole(state)
        assert whole==actual._whole(smaller)
        candidates=original._candidates(state,on,whole)
        assert candidates==actual._candidates(smaller,on,whole)
        for adaptive in (True,False):
            p=original._distribution(state,model['hist'],adaptive)
            assert p==actual._distribution(smaller,model['hist'],adaptive)
            intervals+=len(p)
            for choice in candidates:
                outer=(choice[0][0],choice[-1][1])
                ref=original._expect(outer,p,width)
                assert tuple(v.hex() for v in ref)==tuple(v.hex() for v in actual._expect(outer,p,width))
                expectations+=1
        for x in ((0,)*103,tuple(i*401-5000 for i in range(103))):
            expected=original._choose((state,.7,x),model,on,whole,(original.OPTIONS[5],))
            assert expected==actual._choose((smaller,.7,x),model,on,whole,(original.OPTIONS[5],))
            decision+=1
    return dict(distributions=18,intervals=intervals,vectors=expectations,decisions=decision)
